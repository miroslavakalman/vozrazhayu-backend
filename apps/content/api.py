from django.db.models import F
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from apps.engagement.models import JoinCounter

from .models import Act
from .serializers import PublishedActSerializer
from .throttling import JoinBurstThrottle, JoinThrottle


class ActViewSet(ReadOnlyModelViewSet):
    """GET /acts/, GET /acts/<slug>/, POST /acts/<slug>/join/ . Published acts only."""

    serializer_class = PublishedActSerializer
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        return Act.objects.filter(stage=Act.StageChoices.PUBLISHED).order_by("-published_at")

    @action(detail=True, methods=["post"], throttle_classes=[JoinBurstThrottle, JoinThrottle])
    def join(self, request, slug=None):
        """Anonymous "Присоединиться": a signal in the counter, not an official appeal. No body, no cookies."""
        act = self.get_object()
        if act.kind != Act.KindChoices.DISCUSSED:
            return Response({"detail": "К принятому акту нельзя присоединиться"}, status=status.HTTP_400_BAD_REQUEST)
        counter, _ = JoinCounter.objects.get_or_create(act=act)
        JoinCounter.objects.filter(pk=counter.pk).update(count=F("count") + 1)
        counter.refresh_from_db()
        return Response({"join_count": counter.count}, status=status.HTTP_200_OK)
