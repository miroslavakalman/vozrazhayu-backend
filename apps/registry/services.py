from django.db.models import Count, Q

from .models import Agency, OrvConclusion

DEFAULT_MIN_TOTAL = 10  # below this the agency is flagged "few data" and not compared directly


def compute_rating(date_from=None, date_to=None, min_total=DEFAULT_MIN_TOTAL, order="best"):
    """Share of positive conclusions per agency; agencies without data have zero counts."""
    positive_filter = Q(conclusions__outcome=OrvConclusion.Outcome.POSITIVE)
    negative_filter = Q(conclusions__outcome=OrvConclusion.Outcome.NEGATIVE)
    if date_from:
        positive_filter &= Q(conclusions__date__gte=date_from)
        negative_filter &= Q(conclusions__date__gte=date_from)
    if date_to:
        positive_filter &= Q(conclusions__date__lte=date_to)
        negative_filter &= Q(conclusions__date__lte=date_to)
    rows = Agency.objects.annotate(
        positive=Count("conclusions__id", filter=positive_filter),
        negative=Count("conclusions__id", filter=negative_filter),
    ).values("name", "slug", "positive", "negative")
    result = []
    for r in rows:
        total = r["positive"] + r["negative"]
        result.append({
            "agency": r["name"], "slug": r["slug"],
            "positive": r["positive"], "negative": r["negative"], "total": total,
            "positive_share": round(100 * r["positive"] / total) if total else 0,
            "few_data": total < min_total,
        })
    keys = {
        "best": lambda x: (x["few_data"], -x["positive_share"], -x["total"]),
        "worst": lambda x: (x["few_data"], x["positive_share"], -x["total"]),
        "total": lambda x: -x["total"],
    }
    return sorted(result, key=keys.get(order, keys["best"]))
