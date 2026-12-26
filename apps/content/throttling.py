import hashlib
import hmac

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from rest_framework.throttling import BaseThrottle, SimpleRateThrottle


def _client_address(request):
    remote_addr = request.META.get("REMOTE_ADDR", "")
    trusted_proxy_count = settings.JOIN_TRUSTED_PROXY_COUNT
    if trusted_proxy_count == 0:
        return remote_addr

    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    addresses = [address.strip() for address in forwarded.split(",") if address.strip()]
    if len(addresses) < trusted_proxy_count:
        return remote_addr
    return addresses[-trusted_proxy_count]


def _daily_identifier(request):
    day = timezone.now().strftime("%Y%m%d")
    return hmac.new(
        (settings.SECRET_KEY + day).encode(),
        _client_address(request).encode(),
        hashlib.sha256,
    ).hexdigest()[:32]


class JoinThrottle(SimpleRateThrottle):
    """Rate limit for the anonymous "join" counter without storing network identifiers in clear.

    Mode "salted_hash": the identifier is an HMAC of the client address with a salt that changes every day;
    the key lives in the cache only for the throttle window (<= 24 h). Whether even this counts as processing
    personal data is a LEGAL question (see docs/adr/002-join-counter.md).
    Mode "global": no identifiers at all, one global limit per act.
    """

    scope = "join"

    def get_rate(self):
        if settings.JOIN_RATE_MODE == "global":
            return settings.JOIN_GLOBAL_RATE
        return settings.JOIN_RATE

    def get_ident(self, request):
        return _client_address(request)

    def get_cache_key(self, request, view):
        slug = view.kwargs.get("slug", "")
        if settings.JOIN_RATE_MODE == "global":
            ident = "all"
        else:
            ident = _daily_identifier(request)
        return self.cache_format % {"scope": self.scope, "ident": f"{ident}:{slug}"}


class JoinBurstThrottle(BaseThrottle):
    """Atomically reject rapid duplicate joins without storing a network address."""

    duration = 5

    def allow_request(self, request, view):
        if settings.JOIN_RATE_MODE == "global":
            return True

        slug = view.kwargs.get("slug", "")
        identifier = _daily_identifier(request)
        key = f"join-burst:{identifier}:{slug}"
        return cache.add(key, True, timeout=self.duration)

    def wait(self):
        return self.duration
