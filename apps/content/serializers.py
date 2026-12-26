from rest_framework import serializers

from apps.engagement.models import JoinCounter

from .models import Act, Argument


class ArgumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Argument
        fields = ("title", "plain_text", "letter_text", "basis")


class SimilarActSerializer(serializers.ModelSerializer):
    join_count = serializers.SerializerMethodField()

    class Meta:
        model = Act
        fields = (
            "slug", "title", "kind", "number", "topic", "stage_label", "stage_date",
            "effective_date", "lead", "join_count",
        )

    def get_join_count(self, act):
        counter = JoinCounter.objects.filter(act=act).first()
        return counter.count if counter else 0


class PublishedActSerializer(serializers.ModelSerializer):
    """Public representation. Internal fields (checks, assignee, note, audit) are deliberately absent."""

    tldr = serializers.SerializerMethodField()
    arguments = serializers.SerializerMethodField()
    join_count = serializers.SerializerMethodField()
    similar_acts = serializers.SerializerMethodField()

    class Meta:
        model = Act
        fields = (
            "slug", "title", "official_title", "kind", "number", "topic", "adopting_body", "stage_step", "stage_label",
            "stage_date", "effective_date",
            "discussion_deadline", "lead", "tldr", "before_after", "money", "roles", "unknowns", "destination",
            "sources", "source_url", "source_checked_at", "telegram_post", "arguments", "join_count",
            "similar_acts", "published_at",
        )

    def get_tldr(self, act):
        return {"what": act.tldr_what, "who": act.tldr_who, "next": act.tldr_next}

    def get_arguments(self, act):
        if act.kind != Act.KindChoices.DISCUSSED:
            return []  # enacted acts have no objection arguments and no button
        return ArgumentSerializer(act.arguments.all(), many=True).data

    def get_join_count(self, act):
        counter = JoinCounter.objects.filter(act=act).first()
        return counter.count if counter else 0

    def get_similar_acts(self, act):
        related = (
            act.similar_acts.filter(stage=Act.StageChoices.PUBLISHED)
            .exclude(pk=act.pk)
            .order_by("title", "slug")
        )
        return SimilarActSerializer(related, many=True, context=self.context).data
