import csv
import logging

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt, csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import engine, payfast
from .agents import chat, insights, llm
from .models import AccountOption, Conversation, FinancialProfile, Payment, SavedOption, Subscription
from .serializers import AccountSerializer, ProfileSerializer, RegisterSerializer, ResultSerializer
from .services import as_engine_account, bank_logos, best_by_level, refresh_options, work_out_options
from .web import AddressThrottle, client_address

log = logging.getLogger(__name__)


class NeedsPlus(APIException):
    status_code = 402
    default_detail = "This is part of Plus."


def person(user):
    return {"first_name": user.first_name, "email": user.email, "plus": user.has_plus, "staff": user.is_staff} if user.is_authenticated else None


def profile_of(user):
    return FinancialProfile.objects.filter(user=user).first()


def catalogue(profile, results, saved=()):
    """Every account, each with its result for this profile or why it's out of reach."""
    accounts = list(AccountOption.objects.all())
    found = {r["slug"]: r for r in ResultSerializer(results, many=True).data}
    facts = profile.as_engine_input() if profile else None
    rows = []
    for a, data in zip(accounts, AccountSerializer(accounts, many=True).data):
        result = found.get(a.slug)
        reasons = [] if result or not facts else engine.blockers(as_engine_account(a), facts)
        rows.append({**data, "result": result, "blockers": reasons})
    rows.sort(key=lambda r: (r["result"] is None, r["result"]["rank"] if r["result"] else r["min_annual_income"]))
    return {"as_of": engine.catalogue()["as_of"], "accounts": rows, "saved": list(saved), "best_by_level": best_by_level(profile) if profile else []}


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(APIView):
    """Who is signed in. Also sets the CSRF cookie the front end sends back."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "user": person(request.user), "logos": bank_logos(), "operator": settings.OPERATOR, "privacy_version": settings.PRIVACY_VERSION, "chat_on": llm.ready(),
            "plan": {"price": float(settings.PLUS_PRICE), "library_limit": settings.FREE_LIBRARY_LIMIT, "payments_on": payfast.ready(), "sandbox": settings.PAYFAST["sandbox"]},
        })


# DRF only checks CSRF for signed-in users, so sign-up and login check it themselves.
@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AddressThrottle]
    throttle_scope = "signin"

    def post(self, request):
        form = RegisterSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        user = form.save()
        login(request, user)
        return Response({"user": person(user)}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AddressThrottle]
    throttle_scope = "signin"

    def post(self, request):
        email, password = str(request.data.get("email", "")).strip().lower(), str(request.data.get("password", ""))
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response({"detail": "That email and password don't match."}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        return Response({"user": person(user)})


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Everything stored about the signed-in user, and a way to delete it."""

    def get(self, request):
        profile = profile_of(request.user)
        return Response({
            "user": person(request.user),
            "profile": ProfileSerializer(profile).data if profile else None,
            "qualifying_options": ResultSerializer(request.user.qualifying_options.all(), many=True).data,
            "saved_options": list(request.user.saved_options.values_list("account_id", flat=True)),
            "chats": [{"title": c.title, "started": c.created_at, "messages": [{"from": m.role, "text": m.content, "at": m.created_at} for m in c.messages.all()]}
                      for c in request.user.conversations.prefetch_related("messages")],
            "privacy_notice": {"version": request.user.privacy_version, "seen_at": request.user.privacy_seen_at},
            "payments": [{"amount": float(p.amount), "date": p.received_at, "payfast_id": p.payfast_id} for p in Payment.objects.filter(subscription__user=request.user)],
        })

    def delete(self, request):
        if not request.user.check_password(str(request.data.get("password", ""))):
            return Response({"detail": "That password isn't right."}, status=status.HTTP_400_BAD_REQUEST)
        user = request.user
        for subscription in user.subscriptions.filter(status=Subscription.Status.ACTIVE):
            try:  # never leave someone paying for an account they deleted
                payfast.cancel(subscription)
            except payfast.PayFastError:
                return Response({"detail": "Your account wasn't deleted, because PayFast couldn't cancel your subscription. Try again in a few minutes."}, status=status.HTTP_502_BAD_GATEWAY)
        user.subscriptions.filter(payments=None).delete()
        user.subscriptions.update(token="")
        logout(request)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileView(APIView):
    def get(self, request):
        profile = profile_of(request.user)
        return Response({"profile": ProfileSerializer(profile).data if profile else None})

    def patch(self, request):
        profile = profile_of(request.user)
        form = ProfileSerializer(profile, data=request.data, partial=profile is not None)
        form.is_valid(raise_exception=True)
        with transaction.atomic():
            refresh_options(form.save(user=request.user))
        return Response({"profile": form.data})


class OptionsView(APIView):
    """GET: the signed-in user's stored results. POST: a guest's results, worked out and not stored."""
    throttle_scope = "preview"

    def get_permissions(self):
        return [AllowAny()]

    def get_throttles(self):
        return [AddressThrottle()] if self.request.method == "POST" else []

    def get(self, request):
        user = request.user
        if not user.is_authenticated:
            return Response(catalogue(None, []))
        return Response(catalogue(profile_of(user), user.qualifying_options.all(), user.saved_options.values_list("account_id", flat=True)))

    def post(self, request):
        form = ProfileSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        profile = FinancialProfile(**form.validated_data)
        return Response(catalogue(profile, work_out_options(profile)))


class SavedView(APIView):
    def put(self, request, slug):
        account = get_object_or_404(AccountOption, slug=slug)
        others = request.user.saved_options.exclude(account=account).count()
        if others >= settings.FREE_LIBRARY_LIMIT and not request.user.has_plus:
            raise NeedsPlus(f"The Free plan saves up to {settings.FREE_LIBRARY_LIMIT} accounts. Remove one, or move to Plus.")
        SavedOption.objects.get_or_create(user=request.user, account=account)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, slug):
        SavedOption.objects.filter(user=request.user, account_id=slug).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------- chat ----------
class ChatUnavailable(APIException):
    status_code = 503


class ChatBase(APIView):
    """Saved chats. People reach only their own, and only staff reach the insights agent."""
    throttle_scope = "chat"

    def get_throttles(self):
        return [AddressThrottle()] if self.request.method == "POST" else []

    def mine(self, kind=None):
        rows = self.request.user.conversations.all()
        if not self.request.user.is_staff:
            rows = rows.filter(kind=Conversation.Kind.ACCOUNTS)
        return rows.filter(kind=kind) if kind else rows

    def send(self, kind, conversation=None):
        text = self.request.data.get("text")
        if not isinstance(text, str) or not text.strip():
            return Response({"detail": "Write a message first."}, status=status.HTTP_400_BAD_REQUEST)
        if len(text) > settings.CHAT_MAX_LENGTH:
            return Response({"detail": f"Keep your message under {settings.CHAT_MAX_LENGTH:,} characters."}, status=status.HTTP_400_BAD_REQUEST)
        if chat.used_today(self.request.user) >= settings.CHAT_DAILY_LIMIT:
            raise ChatUnavailable(f"You've sent {settings.CHAT_DAILY_LIMIT} messages today, which is the limit. Come back tomorrow. The rest of the app still works.")
        try:
            return Response(self.show(chat.send(self.request.user, kind, text.strip(), conversation)))
        except llm.Unavailable as e:
            raise ChatUnavailable(str(e))

    @staticmethod
    def show(c):
        return {"id": c.pk, "title": c.title, "updated_at": c.updated_at,
                "messages": [{"id": m.pk, "role": m.role, "content": m.content, "blocked": bool(m.blocked), "results": m.results, "at": m.created_at} for m in c.messages.all()]}


class ChatsView(ChatBase):
    def kind(self, value):
        kind = Conversation.Kind.INSIGHTS if value == "insights" else Conversation.Kind.ACCOUNTS
        if kind == Conversation.Kind.INSIGHTS and not self.request.user.is_staff:
            self.permission_denied(self.request)
        return kind

    def get(self, request):
        return Response({"chats": list(self.mine(self.kind(request.query_params.get("kind"))).values("id", "title", "updated_at")[:100])})

    def post(self, request):
        return self.send(self.kind(request.data.get("kind")))


class ChatView(ChatBase):
    def get(self, request, pk):
        return Response(self.show(get_object_or_404(self.mine(), pk=pk)))

    def post(self, request, pk):
        c = get_object_or_404(self.mine(), pk=pk)
        return self.send(c.kind, c)

    def delete(self, request, pk):
        get_object_or_404(self.mine(), pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class InsightsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(insights.overview())


# ---------- Plus ----------
class CompareView(APIView):
    """Two to four accounts side by side, as JSON or as a CSV file."""

    def get(self, request):
        if not request.user.has_plus:
            raise NeedsPlus("Comparing accounts side by side is part of Plus.")
        slugs = list(dict.fromkeys(request.query_params.getlist("slug")))
        if not 2 <= len(slugs) <= 4:
            return Response({"detail": "Choose two to four accounts."}, status=status.HTTP_400_BAD_REQUEST)
        found = {r["slug"]: r for r in catalogue(profile_of(request.user), request.user.qualifying_options.all())["accounts"]}
        if any(s not in found for s in slugs):
            return Response({"detail": "One of those accounts doesn't exist."}, status=status.HTTP_404_NOT_FOUND)
        accounts = [found[s] for s in slugs]
        if request.query_params.get("as") != "csv":
            return Response({"accounts": accounts})
        response = HttpResponse(content_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="accountfit-comparison.csv"'})
        response.write("\ufeff")  # so Excel reads it as UTF-8
        table = csv.writer(response)
        table.writerow(["", *(f"{a['bank']} {a['name']}" for a in accounts)])
        table.writerow(["Result a month (R)", *(a["result"]["net"] if a["result"] else "; ".join(a["blockers"]) or "Add your income" for a in accounts)])
        for i, (label, _) in enumerate(accounts[0]["criteria"]):
            table.writerow([label, *(a["criteria"][i][1] for a in accounts)])
        return response


class BillingView(APIView):
    def get(self, request):
        s = request.user.subscription
        return Response({
            "plus": request.user.has_plus, "status": s.status if s else None, "paid_until": s.paid_until if s else None,
            "payments": [{"amount": float(p.amount), "date": p.received_at, "reference": p.payfast_id} for p in Payment.objects.filter(subscription__user=request.user)[:24]],
        })

    def post(self, request):
        """Start a checkout. The browser posts the answer to PayFast."""
        if not payfast.ready():
            return Response({"detail": "Payments aren't switched on yet."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        if request.user.subscriptions.filter(status=Subscription.Status.ACTIVE).exists():
            return Response({"detail": "You already have a Plus subscription."}, status=status.HTTP_400_BAD_REQUEST)
        pending = request.user.subscriptions.filter(status=Subscription.Status.PENDING, amount=settings.PLUS_PRICE).first()
        return Response(payfast.checkout(pending or Subscription.objects.create(user=request.user, amount=settings.PLUS_PRICE)))

    def delete(self, request):
        """Cancel. Plus stays on until the paid month ends."""
        subscription = request.user.subscriptions.filter(status=Subscription.Status.ACTIVE).first()
        if not subscription:
            return Response({"detail": "There's no active subscription to cancel."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payfast.cancel(subscription)
        except payfast.PayFastError:
            return Response({"detail": "PayFast couldn't cancel it just now, so your subscription is still active. Try again in a few minutes."}, status=status.HTTP_502_BAD_GATEWAY)
        return self.get(request)


@csrf_exempt  # PayFast's server calls this. The checks in payfast.py decide whether to trust it.
@require_POST
def payfast_notice(request):
    try:
        payfast.receive_notice(request.body.decode("utf-8", "replace"), client_address(request))
    except payfast.BadNotice as e:
        log.warning("PayFast notice refused: %s", e)
        return HttpResponse(status=400)
    except payfast.PayFastError:
        return HttpResponse(status=503)  # PayFast sends it again later
    return HttpResponse(status=200)
