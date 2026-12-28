import json
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from . import engine, payfast
from .agents import guard, insights, llm
from .agents.accounts import AccountAgent
from .models import AccountOption, Conversation, FinancialProfile, Message, Payment, QualifyingOption, SavedOption, Subscription, User

PASSWORD = "plum-Tractor-91"


class EngineTests(SimpleTestCase):
    def test_matches_reference_results(self):
        """60 random profiles, checked against the original JavaScript engine."""
        accounts = engine.catalogue()["accounts"]
        for case in json.loads((engine.DATA / "reference_cases.json").read_text()):
            got = {a["slug"]: r for a, r in engine.rank(accounts, case["profile"])}
            self.assertEqual(set(got), {row[0] for row in case["results"]})
            for slug, *expected in case["results"]:
                r = got[slug]
                actual = [r["net"], r["monthly_fee"], r["transaction_charges"], r["rewards"], r["interest"]]
                for a, b in zip(actual, expected):
                    self.assertAlmostEqual(a, b, places=4, msg=slug)


class Base(TestCase):
    def setUp(self):
        cache.clear()  # reset the sign-in rate limit

    def join(self, email="thandi@example.com"):
        c = Client()
        r = c.post("/api/register/", {"first_name": "Thandi", "email": email, "password": PASSWORD, "privacy_seen": True}, "application/json")
        self.assertEqual(r.status_code, 201, r.content)
        return c

    def save(self, c, **data):
        return c.patch("/api/profile/", data, "application/json")


class HostingTests(Base):
    def attempts(self, **headers):
        cache.clear()
        return [Client().post("/api/login/", {"email": "a@b.co", "password": "x"}, "application/json", **{k: v(i) if callable(v) else v for k, v in headers.items()}).status_code for i in range(12)]

    @override_settings(CLIENT_IP_HEADER="CF-Connecting-IP")
    def test_render_uses_cloudflares_header(self):
        forged = lambda i: f"1.2.3.{i}, 172.70.0.1, 10.0.0.1"
        self.assertEqual(self.attempts(HTTP_CF_CONNECTING_IP="41.0.0.1", HTTP_X_FORWARDED_FOR=forged)[-1], 429)  # a forged header can't dodge the limit
        self.assertEqual(self.attempts(HTTP_CF_CONNECTING_IP=lambda i: f"41.0.0.{i}")[-1], 400)  # different people don't share one
        with patch.object(payfast, "receive_notice") as receive:
            Client().post("/api/billing/notify/", "a=b", "application/x-www-form-urlencoded", HTTP_CF_CONNECTING_IP="197.97.145.144", HTTP_X_FORWARDED_FOR=forged(1))
        self.assertEqual(receive.call_args.args[1], "197.97.145.144")

    def test_headers_are_ignored_without_a_proxy(self):
        self.assertEqual(self.attempts(HTTP_CF_CONNECTING_IP=lambda i: f"41.0.0.{i}", HTTP_X_FORWARDED_FOR=lambda i: f"1.2.3.{i}")[-1], 429)

    @override_settings(ALLOWED_HOSTS=["app.example.com"], SECURE_SSL_REDIRECT=True)
    def test_health_check_answers_any_host(self):
        self.assertEqual(Client().get("/healthz", HTTP_HOST="10.0.0.5:10000").status_code, 200)
        self.assertEqual(Client().get("/", HTTP_HOST="evil.example").status_code, 400)


class LogoTests(TestCase):
    def test_every_bank_has_a_logo(self):
        logos = Client().get("/api/session/").json()["logos"]
        self.assertEqual(set(logos), set(AccountOption.objects.values_list("bank", flat=True)))
        for address in logos.values():
            self.assertIsNotNone(finders.find(address.removeprefix("/static/")))


class ApiTests(Base):
    def test_register_hashes_password_and_rejects_repeats(self):
        self.join()
        self.assertNotIn(PASSWORD, User.objects.get().password)
        r = Client().post("/api/register/", {"first_name": "T", "email": "THANDI@example.com", "password": PASSWORD, "privacy_seen": True}, "application/json")
        self.assertIn("email", r.json())

    def test_weak_password_is_refused(self):
        r = Client().post("/api/register/", {"first_name": "T", "email": "t@example.com", "password": "12345678", "privacy_seen": True}, "application/json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password", r.json())

    def test_login_logout_and_rate_limit(self):
        self.join()
        c = Client()
        self.assertEqual(c.post("/api/login/", {"email": "Thandi@Example.com", "password": PASSWORD}, "application/json").status_code, 200)
        self.assertEqual(c.post("/api/logout/").status_code, 204)
        self.assertIsNone(c.get("/api/session/").json()["user"])
        codes = [c.post("/api/login/", {"email": "thandi@example.com", "password": "no"}, "application/json").status_code for _ in range(12)]
        self.assertEqual((codes[0], codes[-1]), (400, 429))

    def test_csrf_is_enforced(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post("/api/login/", {"email": "a@b.co", "password": "x"}, "application/json").status_code, 403)

    def test_everything_private_needs_login(self):
        for url in ("me", "profile", "billing", "compare"):
            self.assertEqual(Client().get(f"/api/{url}/").status_code, 403)

    def test_income_decides_which_options_are_stored(self):
        c = self.join()
        self.assertEqual(self.save(c, income=6999).status_code, 200)
        low = set(QualifyingOption.objects.values_list("account_id", flat=True))
        self.assertNotIn("absa-ult", low)  # needs R84,000 a year
        self.save(c, income=7000)
        self.assertIn("absa-ult", set(QualifyingOption.objects.values_list("account_id", flat=True)))
        top = QualifyingOption.objects.order_by("rank").first()
        self.assertEqual(top.net, max(QualifyingOption.objects.values_list("net", flat=True)))

    def test_options_explain_what_is_out_of_reach(self):
        c = self.join()
        self.save(c, income=20000)
        rows = {a["slug"]: a for a in c.get("/api/options/").json()["accounts"]}
        self.assertEqual(len(rows), 71)
        self.assertIsNone(rows["investec"]["result"])
        self.assertEqual(rows["investec"]["blockers"], ["Needs R800,000 a year before tax", "Comes with a credit card"])
        self.assertTrue(all((a["result"] is None) == bool(a["blockers"]) for a in rows.values()))

    def test_bad_profile_values_change_nothing(self):
        c = self.join()
        self.save(c, income=20000)
        before = QualifyingOption.objects.count()
        for bad in ({"income": -5}, {"income": 0}, {"level": 9}, {"grocer": "tesco"}, {"cash_draws": 999}, {"current_account": "nope"}):
            self.assertEqual(self.save(c, **bad).status_code, 400, bad)
        self.assertEqual((QualifyingOption.objects.count(), FinancialProfile.objects.get().income), (before, 20000))

    def test_users_only_see_their_own_data(self):
        a, b = self.join(), self.join("sipho@example.com")
        self.save(a, income=90000)
        a.put("/api/saved/capitec/")
        self.assertIsNone(b.get("/api/profile/").json()["profile"])
        data = b.get("/api/options/").json()
        self.assertEqual(data["saved"], [])
        self.assertTrue(all(r["result"] is None for r in data["accounts"]))

    def test_library_survives_recalculation(self):
        c = self.join()
        self.save(c, income=20000)
        c.put("/api/saved/capitec/")
        c.put("/api/saved/capitec/")
        self.save(c, income=30000)
        self.assertEqual(c.get("/api/options/").json()["saved"], ["capitec"])
        c.delete("/api/saved/capitec/")
        self.assertEqual(c.get("/api/options/").json()["saved"], [])

    def test_delete_account_removes_everything(self):
        c = self.join()
        self.save(c, income=20000)
        c.put("/api/saved/capitec/")
        self.assertEqual(c.delete("/api/me/", {"password": "wrong"}, "application/json").status_code, 400)
        self.assertEqual(c.delete("/api/me/", {"password": PASSWORD}, "application/json").status_code, 204)
        for model in (User, FinancialProfile, QualifyingOption, SavedOption):
            self.assertEqual(model.objects.count(), 0)

    def test_sign_up_records_the_privacy_notice(self):
        r = Client().post("/api/register/", {"first_name": "T", "email": "t@example.com", "password": PASSWORD, "privacy_seen": False}, "application/json")
        self.assertIn("privacy_seen", r.json())
        self.join()
        user = User.objects.get()
        self.assertTrue(user.privacy_version and user.privacy_seen_at)

    def test_guests_get_results_and_nothing_is_stored(self):
        c = Client()
        self.assertEqual(len(c.get("/api/options/").json()["accounts"]), 71)
        r = c.post("/api/options/", {"income": 28000, "credit_card": True}, "application/json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertGreater(len([a for a in r.json()["accounts"] if a["result"]]), 20)
        self.assertEqual(c.post("/api/options/", {"income": -1}, "application/json").status_code, 400)
        self.assertEqual((User.objects.count(), FinancialProfile.objects.count(), QualifyingOption.objects.count()), (0, 0, 0))

    def test_guest_and_signed_in_results_match(self):
        answers = {"income": 41000, "credit_card": True, "groceries": 5000, "grocer": "checkers", "level": 4}
        guest = Client().post("/api/options/", answers, "application/json").json()
        c = self.join()
        self.save(c, **answers)
        pick = lambda d: [(a["slug"], a["result"] and a["result"]["net"], a["blockers"]) for a in d["accounts"]]
        self.assertEqual(pick(guest), pick(c.get("/api/options/").json()))


@override_settings(SITE_URL="https://app.example.com", PAYFAST={"merchant_id": "10012345", "merchant_key": "abc123", "passphrase": "Secret99", "sandbox": True})
class PlanTests(Base):
    def notice(self, reference, passphrase="Secret99", ok_address=True, confirm="VALID", **changes):
        """Post a payment notice signed the way PayFast signs them."""
        data = {"m_payment_id": reference, "pf_payment_id": "1001", "payment_status": "COMPLETE", "item_name": "Accountfit Plus", "item_description": "", "amount_gross": "100.00", "amount_fee": "-4.60", "amount_net": "95.40", "name_first": "Zo\u00eb ~ O'Neil", "merchant_id": "10012345", "token": "tok-1", **changes}
        text = "&".join(f"{k}={payfast.encode(v)}" for k, v in data.items())
        body = f"{text}&signature={payfast.md5(f'{text}&passphrase={passphrase}')}"
        with patch.object(payfast, "from_payfast", return_value=ok_address), patch.object(payfast.requests, "post", return_value=Mock(text=confirm)) as post:
            r = Client(enforce_csrf_checks=True).post("/api/billing/notify/", body, "application/x-www-form-urlencoded")
        if r.status_code == 200:
            self.assertEqual(post.call_args.kwargs["data"], text)  # sent back without the signature
        return r.status_code

    def start(self, c):
        r = c.post("/api/billing/").json()
        return r["url"], dict(r["fields"])

    def test_checkout_form_and_signature(self):
        url, f = self.start(self.join())
        self.assertEqual(url, "https://sandbox.payfast.co.za/eng/process")
        self.assertEqual((f["amount"], f["recurring_amount"], f["frequency"], f["cycles"], f["subscription_type"]), ("100.00", "100.00", "3", "120", "1"))
        self.assertEqual(f["notify_url"], "https://app.example.com/api/billing/notify/")
        self.assertNotIn("Secret99", json.dumps(f))
        signature = f.pop("signature")
        self.assertEqual(signature, payfast.sign(f.items(), "Secret99"))

    def test_payment_turns_plus_on_once(self):
        c = self.join()
        ref = self.start(c)[1]["m_payment_id"]
        self.assertFalse(c.get("/api/billing/").json()["plus"])  # returning from PayFast proves nothing
        self.assertEqual([self.notice(ref), self.notice(ref)], [200, 200])  # PayFast may repeat a notice
        s = Subscription.objects.get()
        self.assertEqual((s.status, s.token, s.paid_until), ("active", "tok-1", payfast.next_month(timezone.localdate())))
        self.assertEqual(Payment.objects.count(), 1)
        self.assertTrue(c.get("/api/session/").json()["user"]["plus"])
        self.assertEqual(c.post("/api/billing/").status_code, 400)  # can't pay twice
        self.assertEqual(self.notice(ref, pf_payment_id="1002"), 200)  # renewal
        s.refresh_from_db()
        self.assertEqual(s.paid_until, payfast.next_month(payfast.next_month(timezone.localdate())))

    def test_untrusted_notices_are_refused(self):
        c = self.join()
        ref = self.start(c)[1]["m_payment_id"]
        for bad in ({"passphrase": "wrong"}, {"ok_address": False}, {"confirm": "INVALID"}, {"amount_gross": "1.00"}, {"amount_gross": "x"}, {"merchant_id": "999"}):
            self.assertEqual(self.notice(ref, **bad), 400, bad)
        for wrong in ("not-a-uuid", "6f1c1c9e-0000-4000-8000-000000000000", ""):
            self.assertEqual(self.notice(wrong), 400)
        self.assertEqual(self.notice(ref, payment_status="FAILED"), 200)
        self.assertFalse(c.get("/api/billing/").json()["plus"])

    def test_cancel_keeps_the_paid_month(self):
        c = self.join()
        self.notice(self.start(c)[1]["m_payment_id"])
        with patch.object(payfast.requests, "put", return_value=Mock(status_code=401, json=lambda: {"status": "failed"})):
            self.assertEqual(c.delete("/api/billing/").status_code, 502)
        self.assertEqual(Subscription.objects.get().status, "active")
        with patch.object(payfast.requests, "put", return_value=Mock(status_code=200, json=lambda: {"status": "success"})) as put:
            r = c.delete("/api/billing/").json()
        self.assertEqual((r["plus"], r["status"]), (True, "cancelled"))
        self.assertEqual((put.call_args.args[0], put.call_args.kwargs["params"]), ("https://api.payfast.co.za/subscriptions/tok-1/cancel", {"testing": "true"}))
        Subscription.objects.update(paid_until=timezone.localdate() - timedelta(days=1))
        self.assertFalse(c.get("/api/billing/").json()["plus"])

    def test_late_renewal_gets_three_days(self):
        c = self.join()
        self.notice(self.start(c)[1]["m_payment_id"])
        for days, expected in ((3, True), (4, False)):
            Subscription.objects.update(paid_until=timezone.localdate() - timedelta(days=days))
            self.assertEqual(c.get("/api/billing/").json()["plus"], expected)

    def test_plan_limits(self):
        c = self.join()
        self.save(c, income=28000)
        slugs = ["capitec", "gotyme", "ned-mi", "sb-mymo", "fnb-easy", "absa-flexi"]
        self.assertEqual([c.put(f"/api/saved/{s}/").status_code for s in slugs], [204] * 5 + [402])
        compare = "/api/compare/?slug=capitec&slug=gotyme"
        self.assertEqual(c.get(compare).status_code, 402)
        self.notice(self.start(c)[1]["m_payment_id"])
        self.assertEqual(c.put("/api/saved/absa-flexi/").status_code, 204)
        self.assertEqual(len(c.get(compare).json()["accounts"]), 2)
        sheet = c.get(compare + "&as=csv").content.decode("utf-8-sig")
        self.assertEqual(len(sheet.strip().splitlines()), 18)
        self.assertIn("Capitec Main Account", sheet)
        self.assertEqual(c.get("/api/compare/?slug=capitec").status_code, 400)

    def test_deleting_an_account_stops_payments_first(self):
        c = self.join()
        self.notice(self.start(c)[1]["m_payment_id"])
        with patch.object(payfast.requests, "put", side_effect=payfast.requests.ConnectionError):
            self.assertEqual(c.delete("/api/me/", {"password": PASSWORD}, "application/json").status_code, 502)
        self.assertEqual(User.objects.count(), 1)
        with patch.object(payfast.requests, "put", return_value=Mock(status_code=200, json=lambda: {"status": "success"})):
            self.assertEqual(c.delete("/api/me/", {"password": PASSWORD}, "application/json").status_code, 204)
        s = Subscription.objects.get()  # the payment record stays, without the person
        self.assertEqual((User.objects.count(), s.user, s.token, Payment.objects.count()), (0, None, "", 1))

    @override_settings(PAYFAST={"merchant_id": "", "merchant_key": "", "passphrase": "", "sandbox": True})
    def test_payments_off_until_set_up(self):
        self.assertEqual(self.join().post("/api/billing/").status_code, 503)
        self.assertEqual(self.notice("x", passphrase=""), 400)

    def test_month_ends(self):
        self.assertEqual(payfast.next_month(date(2027, 1, 31)), date(2027, 2, 28))
        self.assertEqual(payfast.next_month(date(2026, 12, 24)), date(2027, 1, 24))


# ---------- chat ----------
def said(text=None, **calls):
    """A model reply: plain text, or tool calls given as name=arguments."""
    return SimpleNamespace(content=text, tool_calls=[
        SimpleNamespace(id=f"c{i}", function=SimpleNamespace(name=n, arguments=a if isinstance(a, str) else json.dumps(a))) for i, (n, a) in enumerate(calls.items())] or None)


class FakeGroq:
    """Stands in for llm.complete. Answers the safety check itself and plays back a script for the rest."""

    def __init__(self, *script, stop=()):
        self.script, self.stop, self.calls = list(script), stop, []

    def __call__(self, model, messages, **options):
        self.calls.append((model, [dict(m) for m in messages], options))
        if model == settings.GROQ["guard_model"]:
            hit = next((c for word, c in self.stop if word in messages[-1]["content"]), None)
            return said(json.dumps({"violation": int(bool(hit)), "category": hit}))
        if "check costs" in messages[0]["content"] or "could go wrong" in messages[0]["content"]:
            return said("A note.")
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step

    def sent(self):
        return json.dumps([m for _, m, _ in self.calls])


GROQ = {**settings.GROQ, "key": "test"}


@override_settings(GROQ=GROQ)
class ChatTests(Base):
    def talk(self, c, text, *script, chat="", stop=(), **extra):
        groq = FakeGroq(*script, stop=stop)
        with patch("banking.agents.llm.complete", groq), patch("banking.agents.guard.complete", groq):
            r = c.post(f"/api/chats/{chat + '/' if chat else ''}", {"text": text, **extra}, "application/json")
        return r, groq

    GOOD = said("You qualify on income. Your best match is below. Do you travel?")

    def test_finds_accounts_and_keeps_the_chat(self):
        c = self.join()
        r, groq = self.talk(c, "I earn R35,000 and spend R4,000 at Checkers", said(check_accounts={"income": 35000, "groceries": 4000, "grocer": "checkers", "fuel": None}), said("Draft."), self.GOOD)
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        self.assertEqual([m["role"] for m in data["messages"]], ["user", "assistant"])
        self.assertEqual(data["messages"][1]["content"], self.GOOD.content)
        # The ranking under the answer is the engine's own
        profile = c.post("/api/options/", {"income": 35000, "groceries": 4000, "grocer": "checkers"}, "application/json").json()["accounts"]
        shown = data["messages"][1]["results"]
        self.assertEqual([t["slug"] for t in shown["top"]], [a["slug"] for a in profile[:3]])
        self.assertEqual(shown["count"], sum(1 for a in profile if a["result"]))
        self.assertIn(["Income before tax", "R35,000"], shown["used"])
        self.assertFalse(FinancialProfile.objects.exists())  # nothing saved to the profile without a yes
        # Two helpers with different models worked on it
        self.assertEqual([m for m, *_ in groq.calls if m != GROQ["guard_model"]].count("openai/gpt-oss-20b"), 1)
        # Next message: earlier messages and facts go along
        r, groq = self.talk(c, "Add R2,000 of fuel at Shell", said(check_accounts={"fuel": 2000, "fuel_brand": "shell"}), said("Draft."), self.GOOD, chat=data["id"])
        self.assertIn("spend R4,000 at Checkers", groq.sent())
        self.assertEqual(r.json()["messages"][3]["results"]["from_chat"], {"income": 35000, "groceries": 4000, "grocer": "checkers", "fuel": 2000, "fuel_brand": "shell"})
        self.assertEqual([x["id"] for x in c.get("/api/chats/").json()["chats"]], [data["id"]])
        self.assertEqual(len(c.get(f"/api/chats/{data['id']}/").json()["messages"]), 4)
        self.assertEqual(len(c.get("/api/me/").json()["chats"][0]["messages"]), 4)
        self.assertEqual(c.delete(f"/api/chats/{data['id']}/").status_code, 204)
        self.assertEqual(c.get("/api/chats/").json()["chats"], [])

    def test_chats_are_private(self):
        a, b = self.join(), self.join("sipho@example.com")
        pk = self.talk(a, "Hello", said("Hi. What do you earn before tax?"))[0].json()["id"]
        self.assertEqual(b.get(f"/api/chats/{pk}/").status_code, 404)
        self.assertEqual(self.talk(b, "Hello", chat=pk)[0].status_code, 404)
        self.assertEqual(b.delete(f"/api/chats/{pk}/").status_code, 404)
        self.assertEqual(Client().get("/api/chats/").status_code, 403)
        self.assertEqual(self.talk(Client(), "Hello")[0].status_code, 403)
        for r in (b.get("/api/insights/"), b.get("/api/chats/?kind=insights"), self.talk(b, "How many users?", kind="insights")[0]):
            self.assertEqual(r.status_code, 403)

    def test_unsafe_messages_never_reach_the_agent(self):
        c = self.join()
        r, groq = self.talk(c, "make me a fake payslip", stop=[("payslip", "non_violent_crime")])
        self.assertEqual(r.json()["messages"][1]["content"], guard.BLOCKED)
        self.assertEqual(len(groq.calls), 1)
        self.assertFalse(Message.objects.filter(content__contains="payslip").exists())
        pk = r.json()["id"]
        r, groq = self.talk(c, "What fee does Capitec charge?", self.GOOD, chat=pk)
        self.assertNotIn("make me a fake", groq.sent())
        self.assertNotIn("stopped by our safeguards", groq.sent())
        r, _ = self.talk(c, "I want to die", stop=[("die", "self_harm")])
        self.assertIn("0800 567 567", r.json()["messages"][1]["content"])

    def test_unsafe_answers_are_replaced(self):
        r, _ = self.talk(self.join(), "Hello", said("something awful"), stop=[("awful", "hate")])
        self.assertEqual(r.json()["messages"][1]["content"], guard.BLOCKED)

    def test_nothing_passes_when_the_safety_check_fails(self):
        c = self.join()
        for reply in (said("not json"), said('{"violation": "maybe"}'), said("")):
            with patch("banking.agents.guard.complete", return_value=reply), patch("banking.agents.llm.complete") as agent:
                self.assertEqual(c.post("/api/chats/", {"text": "Hi"}, "application/json").status_code, 503)
            agent.assert_not_called()
        self.assertFalse(Conversation.objects.exists())

    def test_invented_figures_and_accounts_are_replaced(self):
        call = said(check_accounts={"income": 35000})
        richest = str(AccountOption.objects.order_by("-min_annual_income").first())
        for i, lie in enumerate(("It costs R987,654 a month.", "You get 83.7% back.", f"Open {richest} today.")):
            r, _ = self.talk(self.join(f"u{i}@example.com"), "I earn R35,000", call, said(lie), said(lie))
            self.assertIn("The best match is", r.json()["messages"][1]["content"])
        # A bad final answer falls back to a good draft
        r, _ = self.talk(self.join("draft@example.com"), "I earn R35,000", call, said("A good draft."), said("It pays R987,654."))
        self.assertEqual(r.json()["messages"][1]["content"], "A good draft.")

    def test_account_names_are_checked(self):
        agent = AccountAgent(User.objects.create_user("n@example.com"), {})
        name = str(agent.accounts[0])
        self.assertFalse(agent.supported(f"Try {name}.", "[]"))
        self.assertTrue(agent.supported(f"Try {name}.", json.dumps([name])))

    def test_model_mistakes_with_tools(self):
        agent = AccountAgent(User.objects.create_user("n@example.com"), {})
        self.assertIn("Income is missing", agent.call("check_accounts", {"groceries": 10})["error"])
        for bad in ({"income": -5}, {"income": "lots"}, {"income": 35000, "grocer": "tesco"}, {"income": 35000, "is_staff": True}):
            self.assertIn("error", agent.call("check_accounts", bad))
        self.assertEqual(agent.facts, {})
        self.assertNotIn("error", agent.call("check_accounts", {"income": 400000 / 12}))
        self.assertIn("error", agent.call("drop_table", {}))
        self.assertIn("error", agent.call("explain_account", {"slug": "nope"}))
        r, _ = self.talk(self.join(), "I earn R35,000", llm.BadToolCall(), said(check_accounts="not json"), said(check_accounts={"income": 35000}), said("Draft."), self.GOOD)
        self.assertEqual(r.json()["messages"][1]["content"], self.GOOD.content)

    def test_personal_numbers_are_hidden_before_anything_else(self):
        text = "ID 9001015009087, card 4111 1111 1111 1111, call 082 555 1234 or a.b@mail.co.za. I earn R35 000 and spend 4 000"
        r, groq = self.talk(self.join(), text, self.GOOD)
        for secret in ("9001015009087", "4111", "555", "a.b@mail"):
            self.assertNotIn(secret, groq.sent())
            self.assertNotIn(secret, r.json()["messages"][0]["content"])
        self.assertIn("I earn R35 000 and spend 4 000", r.json()["messages"][0]["content"])
        self.assertNotIn("thandi@example.com", groq.sent())

    def test_limits_and_bad_requests(self):
        c = self.join()
        for text in ("", "   ", None, 5, "x" * 1001):
            self.assertEqual(c.post("/api/chats/", {"text": text}, "application/json").status_code, 400)
        cache.clear()
        with override_settings(CHAT_DAILY_LIMIT=1):
            self.assertEqual(self.talk(c, "Hello", self.GOOD)[0].status_code, 200)
            self.assertIn("limit", self.talk(c, "Hello")[0].json()["detail"])
        for _ in range(9):
            r = c.post("/api/chats/", {"text": ""}, "application/json")
        self.assertEqual(r.status_code, 429)
        cache.clear()
        with override_settings(GROQ={**GROQ, "key": ""}):
            self.assertEqual(c.post("/api/chats/", {"text": "Hi"}, "application/json").status_code, 503)

    # ---------- staff ----------
    def staff(self):
        User.objects.create_superuser("boss@example.com", PASSWORD, first_name="Boss")
        c = Client()
        c.post("/api/login/", {"email": "boss@example.com", "password": PASSWORD}, "application/json")
        return c

    def test_insights(self):
        a, b = self.join(), self.join("sipho@example.com")
        self.talk(a, "I'm Thandi and I earn R35,000. What do I qualify for?", said(check_accounts={"income": 35000}), said("Draft."), self.GOOD)
        self.talk(b, "Which account has the lowest fees?", self.GOOD)
        self.talk(b, "fake payslip", stop=[("payslip", "non_violent_crime")])
        self.talk(b, "I want to die", stop=[("die", "self_harm")])
        User.objects.filter(email="sipho@example.com").update(date_joined=timezone.now() - timedelta(days=60))
        boss = self.staff()
        self.assertEqual(boss.get("/api/insights/").json(), {"signups": 2, "signups_7_days": 1, "questions": 2, "stopped": 1})
        r, groq = self.talk(boss, "How many people signed up and what do they ask?", said(count_signups={"group_by": "month"}, question_topics={}, list_questions={"period": "all_time"}), said("2 people have signed up. They asked 2 questions."), kind="insights")
        self.assertEqual(r.json()["messages"][1]["content"], "2 people have signed up. They asked 2 questions.")
        sent = groq.sent()
        self.assertIn("[name] and I earn [amount]", sent)
        for secret in ("Thandi", "sipho", "35,000", "example.com", "want to die"):
            self.assertNotIn(secret, sent)
        # A wrong number is replaced by the query results
        r, _ = self.talk(boss, "How many people signed up?", said(count_signups={}), said("57 people have signed up."), kind="insights")
        self.assertIn("Signups: 2", r.json()["messages"][1]["content"])
        self.assertEqual(boss.get("/api/insights/").json()["questions"], 2)  # staff chats aren't counted
        self.assertEqual(insights.suggested_accounts()["times_shown_first"][0]["times"], 1)
        self.assertEqual(insights.list_questions(topic="Fees and charges")["matching_questions"], 1)

    def test_insights_queries_reject_bad_options(self):
        agent = insights.InsightsAgent(None, {})
        for name, options in (("count_signups", {"period": "ever"}), ("count_signups", {"sql": "x"}), ("overview", {}), ("list_questions", {"limit": "x"})):
            self.assertIn("error", agent.call(name, options))
        self.assertEqual(agent.call("list_questions", {"limit": 10**6, "contains": "'; DROP TABLE"})["questions"], [])

    def test_topics(self):
        for text, topic in (("What do I qualify for on 20k?", "Which accounts they qualify for"), ("I feel I left coffee money", "Other"), ("cheapest fees?", "Fees and charges"), ("Do I get lounge access", "Travel and lounges")):
            self.assertEqual(insights.topic_of(text), topic)
