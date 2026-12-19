import hashlib
import hmac

from django.conf import settings
from django.utils import timezone
from rest_framework.throttling import SimpleRateThrottle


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

    def get_cache_key(self, request, view):
        slug = view.kwargs.get("slug", "")
        if settings.JOIN_RATE_MODE == "global":
            ident = "all"
        else:
            day = timezone.now().strftime("%Y%m%d")
            ident = hmac.new((settings.SECRET_KEY + day).encode(), self.get_ident(request).encode(),
                             hashlib.sha256).hexdigest()[:32]
        return self.cache_format % {"scope": self.scope, "ident": f"{ident}:{slug}"}
