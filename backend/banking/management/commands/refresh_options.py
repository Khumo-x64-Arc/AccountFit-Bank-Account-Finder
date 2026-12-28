from django.core.management.base import BaseCommand

from banking.models import FinancialProfile
from banking.services import load_catalogue, refresh_options


class Command(BaseCommand):
    help = "Reload data/catalogue.json and recalculate every user's qualifying options."

    def handle(self, *args, **options):
        load_catalogue()
        profiles = FinancialProfile.objects.all()
        for profile in profiles:
            refresh_options(profile)
        self.stdout.write(self.style.SUCCESS(f"Catalogue loaded. Recalculated {len(profiles)} profiles."))
