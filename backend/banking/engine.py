"""Eligibility and monthly cost arithmetic. No Django imports, so it can be tested on its own.

An account is a dict with the fields of catalogue.json. A profile is a dict with the
field names of FinancialProfile. All amounts are rand.
"""
import json
from functools import lru_cache
from math import ceil, floor, inf
from pathlib import Path

DATA = Path(__file__).parent / "data"


@lru_cache
def catalogue():
    return json.loads((DATA / "catalogue.json").read_text(encoding="utf-8"))


def _curve(name, level):
    return catalogue()["curves"][name][level - 1]


def _instant_fee(rule, amount):
    if isinstance(rule, list):  # ["flat", fee]
        return rule[1]
    if rule == "disc":
        return 1 if amount <= 100 else 5 if amount < 1000 else min(40, amount * 0.0055)
    if rule == "sb":
        return 2 if amount < 100 else 7 if amount <= 2000 else 50
    if rule == "go":
        return 0 if amount < 5000 else 7
    limit, low, high = {"absa": (3000, 5.5, 50), "nedP": (3000, 10, 50), "inv": (3000, 10, 40), "big": (1000, 10, 25)}[rule]
    return low if amount <= limit else high


def cash_fee(rule, count, amount):
    """Fee for `count` withdrawals of `amount`. Rules are a flat fee or [kind, ...numbers]."""
    if not isinstance(rule, list):
        return rule * count
    total = count * amount
    if not total:
        return 0
    kind, *n = rule
    over = lambda free: max(0, total - free)
    if kind == "free":
        return 0
    if kind == "k":  # per R1,000 of each withdrawal
        return count * ceil(amount / 1000) * n[0]
    if kind == "bk":  # base + per R1,000
        return count * (n[0] + ceil(amount / 1000) * n[1])
    if kind == "h":  # base + per R100
        return count * n[0] + total / 100 * n[1]
    if kind == "fh":  # free pool, then per R100
        return over(n[0]) / 100 * n[1]
    if kind == "fbh":  # free pool, then base + per R100
        return n[1] + over(n[0]) / 100 * n[2] if over(n[0]) else 0
    if kind == "fk":  # free pool, then per R1,000
        return ceil(over(n[0]) / 1000) * n[1]
    if kind == "t":  # per R1,000 up to a limit, then per R100
        return ceil(min(total, n[1]) / 1000) * n[0] + over(n[1]) / 100 * n[2]
    if kind == "n":  # free count, then base + per R100
        return max(0, count - n[0]) * (n[1] + amount / 100 * n[2])
    if kind == "pool":  # free pool, then a fee per withdrawal
        return ceil(over(n[0]) / amount) * n[1]
    if kind == "step":  # per started step
        return ceil(total / n[0]) * n[1]
    raise ValueError(f"Unknown cash rule {kind}")


def _rate(rule, level):
    """rule is [maximum rate, curve or 0, minimum rate]."""
    if not rule:
        return 0
    if not rule[1]:
        return rule[0]
    low = rule[2] if len(rule) > 2 else 0
    return low + (rule[0] - low) * _curve(rule[1], level)


def _shop_rate(shops, shop, will_switch, level):
    if not shops:
        return 0
    if will_switch:
        return max(_rate(r, level) for r in shops.values())
    return _rate(shops.get(shop) or shops.get("any"), level)


def _flights(spec, count, fare, level):
    if not spec or not count:
        return 0
    if spec.get("flat"):
        return min(spec["yearCap"], spec["flat"] * count)
    discounted = min(count, spec["n"])
    each = min(fare * _rate(spec["r"], level), spec.get("each") or inf)
    return discounted * each + (count - discounted) * fare * (spec.get("then") or 0)


def price(account, p, level=None):
    """Monthly result of holding `account` for profile `p`."""
    level = level or p["level"]
    rules = account["rules"]
    w, t, switch = rules["rewards"], rules["tx"], p["switch_shops"]
    healthy = p["healthy_share"] / 100
    card_spend = sum(p[k] for k in ("groceries", "pharmacy", "baby", "fuel", "rides", "other_card"))
    share = w["shareCap"] * card_spend if w.get("shareCap") else inf
    partner_max = w.get("partnerMax") or inf
    cap = lambda key: w.get(key) or inf

    rewards = {}
    basket = p["groceries"] * (healthy if w.get("grocQ") else 1)
    rewards["groceries"] = min(min(basket, cap("grocCap"), share) * _shop_rate(w.get("groc"), p["grocer"], switch, level), partner_max)
    if w.get("voucher"):
        value = max(w["voucher"].values()) if switch else w["voucher"].get(p["grocer"], 0)
        rewards["groceries"] = min(p["groceries"], value * _curve("est", level))

    care_share = healthy if w.get("careQ") else 1
    room = min(cap("careCap"), share)
    pharmacy = min(p["pharmacy"] * care_share, room)
    rewards["pharmacy"] = min(pharmacy * _shop_rate(w.get("care"), p["pharmacy_store"], switch, level), partner_max)
    baby = min(p["baby"] * care_share, room - pharmacy) * _shop_rate(w.get("baby"), p["pharmacy_store"], switch, level)
    rewards["baby"] = min(baby, partner_max, partner_max - rewards["pharmacy"])

    fuel_rate = _shop_rate(w.get("fuel"), p["fuel_brand"], switch, level)
    ride_rate = _rate(w.get("ride"), level)
    fuel = min(p["fuel"], cap("fuelCap"), share) if fuel_rate else 0
    rides = p["rides"] if ride_rate else 0
    if w.get("fuelRideCap") and fuel + rides > w["fuelRideCap"]:
        fuel = min(fuel, w["fuelRideCap"])
        rides = w["fuelRideCap"] - fuel
    rewards["fuel"] = min(fuel * fuel_rate, partner_max)
    rewards["rides"] = rides * ride_rate

    local = _flights(w.get("loc"), p["local_flights"], p["local_fare"], level)
    intl = _flights(w.get("intl"), p["intl_trips"], p["intl_fare"], level)
    if w.get("flightCap") and local + intl > w["flightCap"]:
        scale = w["flightCap"] / (local + intl)
        local, intl = local * scale, intl * scale
    rewards["local_flights"] = local / 12
    rewards["international_flights"] = intl / 12
    rewards["hotels_and_car_hire"] = (p["hotels"] * _rate(w.get("hotel"), level) + p["car_hire"] * _rate(w.get("car"), level)) / 12
    rewards["general_spend"] = min(p["other_card"], cap("spendCap")) * _rate(w.get("spend"), level)

    low, high, *limit = rules["interest"]
    interest = min(p["balance"], limit[0] if limit else inf) * (low + (high - low) * _curve("est", level)) / 12

    fee = rules["fee"] + rules["yearly"] / 12 + ((rules["overdraft"] or 0) if p["overdraft"] else 0)
    total_rewards, left_out = sum(rewards.values()), False
    if rules["optional_rewards"] and total_rewards < rules["optional_rewards"]:
        fee -= rules["optional_rewards"]  # the paid rewards programme isn't worth joining
        rewards, total_rewards, left_out = dict.fromkeys(rewards, 0), 0, True

    charges = {
        "cash": cash_fee(t[p["cash_at"]], p["cash_draws"], p["cash_amount"]),
        "debit_orders": p["debits"] * t["deb"],
        "eft": p["efts"] * t["eft"],
        "instant_payments": 0,
        "cash_deposits": cash_fee(t["dep"], 1, p["deposit"]) if p["deposit"] else 0,
    }
    if p["instants"]:
        free = max(t.get("ipFree") or 0, floor(t["ipPool"] / max(1, p["instant_amount"])) if t.get("ipPool") else 0)
        charges["instant_payments"] = max(0, p["instants"] - free) * _instant_fee(t["ip"], p["instant_amount"])
    total_charges = sum(charges.values())
    return {
        "net": total_rewards + interest - fee - total_charges, "monthly_fee": fee, "transaction_charges": total_charges,
        "rewards": total_rewards, "interest": interest, "charge_items": charges, "reward_items": rewards, "rewards_left_out": left_out,
    }


def blockers(account, p):
    """Reasons this profile can't have the account. An empty list means it qualifies."""
    annual, out = p["income"] * 12, []
    if annual < account["min_annual_income"]:
        out.append(f"Needs R{account['min_annual_income']:,.0f} a year before tax")
    if account["max_annual_income"] and annual > account["max_annual_income"]:
        out.append(f"Only for income up to R{account['max_annual_income']:,.0f} a year")
    if account["needs_credit_card"] and not p["credit_card"]:
        out.append("Comes with a credit card")
    if p["overdraft"] and account["overdraft_fee"] is None:
        out.append("No overdraft")
    if p["lounge"] and not account["includes_lounge"]:
        out.append("No lounge visits included")
    return out


def rank(accounts, p, level=None):
    """Qualifying accounts with their results, best first."""
    rows = [(a, price(a, p, level)) for a in accounts if not blockers(a, p)]
    return sorted(rows, key=lambda r: (-r[1]["net"], r[1]["monthly_fee"]))
