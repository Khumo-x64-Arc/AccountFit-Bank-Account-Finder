"""PayFast: checkout, payment notices (ITN) and cancelling.

Follows PayFast's own PHP SDK, github.com/Payfast/payfast-php-sdk.
"""
import calendar
import hashlib
import hmac
import logging
import socket
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qsl, quote_plus

import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Payment, Subscription

log = logging.getLogger(__name__)
HOSTS = ["www.payfast.co.za", "sandbox.payfast.co.za", "w1w.payfast.co.za", "w2w.payfast.co.za"]
API = "https://api.payfast.co.za"


class PayFastError(Exception):
    """PayFast couldn't be reached or refused a request."""


class BadNotice(Exception):
    """A payment notice failed a check, so it isn't trusted."""


def config():
    return settings.PAYFAST


def ready():
    c = config()
    return bool(c["merchant_id"] and c["merchant_key"] and c["passphrase"])


def base_url():
    return "https://sandbox.payfast.co.za" if config()["sandbox"] else "https://www.payfast.co.za"


def encode(value):
    """Encode like PHP's urlencode, which PayFast signs with."""
    return quote_plus(str(value), safe="").replace("~", "%7E")


def md5(text):
    return hashlib.md5(text.encode()).hexdigest()


def sign(pairs, passphrase):
    """Sign checkout fields in the order they're sent."""
    text = "&".join(f"{k}={encode(str(v).strip())}" for k, v in pairs if str(v).strip())
    return md5(f"{text}&passphrase={encode(passphrase.strip())}")


def checkout(subscription):
    """The form the browser posts to PayFast to start a monthly subscription."""
    c, user, site = config(), subscription.user, settings.SITE_URL
    # PayFast checks the signature against this order. Don't rearrange it.
    fields = [
        ("merchant_id", c["merchant_id"]), ("merchant_key", c["merchant_key"]),
        ("return_url", f"{site}/app/plan?payment=done"), ("cancel_url", f"{site}/app/plan?payment=stopped"),
        ("notify_url", f"{site}/api/billing/notify/"),
        ("name_first", user.first_name), ("email_address", user.email),
        ("m_payment_id", subscription.reference), ("amount", f"{subscription.amount:.2f}"),
        ("item_name", "Accountfit Plus"), ("item_description", "Monthly subscription"),
        ("subscription_type", 1), ("recurring_amount", f"{subscription.amount:.2f}"),
        ("frequency", 3),  # monthly
        # Monthly until cancelled, for up to ten years. 0 would mean no end, but PayFast's own code leaves
        # a 0 out of the signature, so a real number avoids a mismatch.
        ("cycles", 120),
    ]
    fields = [(k, str(v).strip()) for k, v in fields if str(v).strip()]
    return {"url": f"{base_url()}/eng/process", "fields": [*fields, ("signature", sign(fields, c["passphrase"]))]}


def next_month(day):
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


# ---------- Payment notices ----------
def from_payfast(address):
    allowed = set()
    for host in HOSTS:
        try:
            allowed.update(info[4][0] for info in socket.getaddrinfo(host, 443))
        except OSError:
            log.warning("Couldn't look up %s", host)
    return address in allowed


def confirmed_by_payfast(text):
    try:
        r = requests.post(f"{base_url()}/eng/query/validate", data=text, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=20)
        r.raise_for_status()
    except requests.RequestException as e:
        raise PayFastError("Couldn't confirm the notice") from e
    return r.text.strip() == "VALID"


def receive_notice(body, address):
    """Check a notice in the four ways PayFast asks for, then act on it."""
    pairs = parse_qsl(body, keep_blank_values=True)
    data = dict(pairs)
    signed = []
    for key, value in pairs:  # everything before the signature is signed, blanks included
        if key == "signature":
            break
        signed.append(f"{key}={encode(value)}")
    text = "&".join(signed)
    expected = md5(f"{text}&passphrase={encode(config()['passphrase'])}")
    if not ready() or not hmac.compare_digest(expected, data.get("signature", "")):
        raise BadNotice("signature")
    if not from_payfast(address):
        raise BadNotice(f"address {address}")
    if data.get("merchant_id") != config()["merchant_id"]:
        raise BadNotice("merchant")
    status = data.get("payment_status")
    try:
        subscription = Subscription.objects.get(reference=data.get("m_payment_id", ""))
    except (Subscription.DoesNotExist, ValidationError) as e:  # ValidationError: not a UUID
        raise BadNotice("reference") from e
    if status == "COMPLETE":
        try:
            amount = Decimal(data.get("amount_gross", ""))
        except InvalidOperation as e:
            raise BadNotice("amount") from e
        if amount != subscription.amount:
            raise BadNotice("amount")
    if not confirmed_by_payfast(text):
        raise BadNotice("PayFast didn't confirm it")

    if status == "COMPLETE":
        record_payment(subscription, data["pf_payment_id"], subscription.amount, data.get("token", ""))
    elif status == "CANCELLED":
        mark_cancelled(subscription)


def record_payment(subscription, payfast_id, amount, token=""):
    """Store a payment once and extend access by a month. Repeat notices change nothing."""
    with transaction.atomic():
        s = Subscription.objects.select_for_update().get(pk=subscription.pk)
        try:
            with transaction.atomic():
                Payment.objects.create(subscription=s, payfast_id=payfast_id, amount=amount)
        except IntegrityError:
            return False
        today = timezone.localdate()
        s.paid_until = next_month(max(s.paid_until or today, today))
        s.token = token or s.token
        if s.status == s.Status.PENDING:
            s.status = s.Status.ACTIVE
        s.save()
    return True


def mark_cancelled(subscription):
    Subscription.objects.filter(pk=subscription.pk).exclude(status=Subscription.Status.CANCELLED).update(
        status=Subscription.Status.CANCELLED, cancelled_at=timezone.now())


# ---------- Cancelling ----------
def cancel(subscription):
    """Stop future payments at PayFast. Access lasts until the paid month ends."""
    if not subscription.token:
        raise PayFastError("No PayFast token stored")
    headers = {"merchant-id": config()["merchant_id"], "version": "v1", "timestamp": timezone.localtime().isoformat(timespec="seconds")}
    signed = sorted({**headers, "passphrase": config()["passphrase"]}.items())
    headers["signature"] = md5("&".join(f"{k}={encode(v)}" for k, v in signed))
    try:
        r = requests.put(f"{API}/subscriptions/{subscription.token}/cancel", headers=headers, params={"testing": "true"} if config()["sandbox"] else None, timeout=30)
        answer = r.json()
    except (requests.RequestException, ValueError) as e:
        raise PayFastError("PayFast didn't answer") from e
    if r.status_code != 200 or answer.get("status") != "success":
        log.error("PayFast refused to cancel: %s", r.status_code)
        raise PayFastError("PayFast refused to cancel")
    mark_cancelled(subscription)
