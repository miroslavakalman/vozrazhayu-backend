import json
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.content.models import Act
from apps.content.serializers import PublishedActSerializer
from apps.registry.services import DEFAULT_MIN_TOTAL, compute_rating


class Command(BaseCommand):
    help = "Export published acts as static JSON for the public site (contour A). Writes into EXPORT_DIR."

    def handle(self, *args, **options):
        out = settings.EXPORT_DIR
        acts_dir = out / "acts"
        acts_dir.mkdir(parents=True, exist_ok=True)
        acts = list(Act.objects.filter(stage=Act.StageChoices.PUBLISHED).order_by("-published_at"))
        index = []
        for act in acts:
            data = PublishedActSerializer(act).data
            (acts_dir / f"{act.slug}.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
            index.append({"slug": act.slug, "title": act.title, "kind": act.kind, "join_count": data["join_count"]})
        published_slugs = {act.slug for act in acts}
        for stale_file in acts_dir.glob("*.json"):
            if stale_file.stem not in published_slugs:
                stale_file.unlink()
        (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
        rating = {
            "demo": False,
            "generated_on": date.today().isoformat(),
            "min_total": DEFAULT_MIN_TOTAL,
            "agencies": compute_rating(),
        }
        (out / "rating.json").write_text(
            json.dumps(rating, ensure_ascii=False, indent=2), encoding="utf-8")
        self.stdout.write(f"Exported {len(index)} acts to {out}")
