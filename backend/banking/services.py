from pathlib import Path

from django.db import transaction

from . import engine
from .models import AccountOption, FinancialProfile, QualifyingOption


def load_catalogue(model=AccountOption):
    """Create or update every account in catalogue.json."""
    for row in engine.catalogue()["accounts"]:
        values = {k: v for k, v in row.items() if k != "slug"}
        model.objects.update_or_create(slug=row["slug"], defaults=values)


def as_engine_account(a):
    return {
        "slug": a.slug, "min_annual_income": a.min_annual_income, "max_annual_income": a.max_annual_income,
        "needs_credit_card": a.needs_credit_card, "includes_lounge": a.includes_lounge,
        "overdraft_fee": a.overdraft_fee, "rules": a.rules,
    }


def work_out_options(profile):
    """The accounts this profile qualifies for, best first. Nothing is stored."""
    accounts = [as_engine_account(a) for a in AccountOption.objects.all()]
    return [
        QualifyingOption(
            user_id=profile.user_id, account_id=a["slug"], rank=i, rewards_left_out=r["rewards_left_out"],
            reward_items={k: round(v, 2) for k, v in r["reward_items"].items() if v >= 0.01},
            **{k: round(r[k], 2) for k in ("net", "monthly_fee", "transaction_charges", "rewards", "interest")},
        )
        for i, (a, r) in enumerate(engine.rank(accounts, profile.as_engine_input()), 1)
    ]


def refresh_options(profile):
    """Work out the user's qualifying accounts and store them."""
    rows = work_out_options(profile)
    with transaction.atomic():
        FinancialProfile.objects.select_for_update().get(pk=profile.pk)  # two saves at once take turns
        QualifyingOption.objects.filter(user_id=profile.user_id).delete()
        QualifyingOption.objects.bulk_create(rows)


def best_by_level(profile):
    """The top account at each reward level, to show how much the ranking depends on it."""
    accounts = {a.slug: a for a in AccountOption.objects.all()}
    data, p, out = [as_engine_account(a) for a in accounts.values()], profile.as_engine_input(), []
    for level in range(1, 6):
        rows = engine.rank(data, p, level)
        if rows:
            account, result = rows[0]
            out.append({"level": level, "slug": account["slug"], "label": str(accounts[account["slug"]]), "net": round(result["net"], 2)})
    return out


LOGOS = Path(__file__).parent / "static" / "logos"


def bank_logos():
    """Addresses of the logo files in static/logos, each named after its bank."""
    names = {b.lower().replace(" ", "-"): b for b in AccountOption.objects.order_by().values_list("bank", flat=True).distinct()}
    return {names[f.stem]: f"/static/logos/{f.name}" for f in LOGOS.glob("*.*") if f.stem in names}
