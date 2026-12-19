from datetime import date

from django.utils.dateparse import parse_date
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services import DEFAULT_MIN_TOTAL, compute_rating


@api_view(["GET"])
def rating(request):
    """GET /registry/rating/?from=2026-01-01&to=2026-12-31&order=best|worst|total&min_total=10"""
    date_from = parse_date(request.query_params.get("from", "") or "")
    date_to = parse_date(request.query_params.get("to", "") or "")
    try:
        min_total = int(request.query_params.get("min_total", DEFAULT_MIN_TOTAL))
    except ValueError:
        min_total = DEFAULT_MIN_TOTAL
    rows = compute_rating(date_from, date_to, min_total, request.query_params.get("order", "best"))
    return Response({
        "generated_on": date.today().isoformat(),
        "min_total": min_total,
        "note": "Данные из заключений об ОРВ. Указывайте дату выгрузки и источник при публикации.",
        "agencies": rows,
    })
