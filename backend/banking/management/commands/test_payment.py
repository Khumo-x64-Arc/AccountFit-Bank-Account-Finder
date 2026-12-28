import uuid

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from banking import payfast
from banking.models import Subscription, User


class Command(BaseCommand):
    help = "Development only: turn on Plus for a user as if PayFast had confirmed a payment. No money moves."

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, email, **options):
        if not settings.DEBUG:
            raise CommandError("This only works while DJANGO_DEBUG=1.")
        user = User.objects.filter(email=email.lower()).first()
        if not user:
            raise CommandError("No user has that email.")
        s = user.subscriptions.exclude(status=Subscription.Status.CANCELLED).first() or Subscription.objects.create(user=user, amount=settings.PLUS_PRICE)
        payfast.record_payment(s, f"test-{uuid.uuid4().hex[:12]}", s.amount)
        s.refresh_from_db()
        self.stdout.write(self.style.SUCCESS(f"{user.email} has Plus until {s.paid_until}."))
