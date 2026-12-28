"""Request helpers that depend on where the app is hosted."""
from django.conf import settings
from django.http import HttpResponse
from rest_framework.throttling import ScopedRateThrottle


def client_address(request):
    """The caller's IP address.

    CLIENT_IP_HEADER must name a header the host sets itself. Otherwise callers could choose their own address.
    When a header lists several addresses, only the last one was added by our own proxy.
    """
    direct = request.META.get("REMOTE_ADDR", "")
    if not settings.CLIENT_IP_HEADER:
        return direct
    value = request.META.get("HTTP_" + settings.CLIENT_IP_HEADER.upper().replace("-", "_"), "")
    return value.split(",")[-1].strip() or direct


class AddressThrottle(ScopedRateThrottle):
    def get_ident(self, request):
        return client_address(request)


class HealthCheck:
    """Answers /healthz before the host and HTTPS checks, which the host's own checker can't pass."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return HttpResponse("ok", content_type="text/plain") if request.path == "/healthz" else self.get_response(request)
