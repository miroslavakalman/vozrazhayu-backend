import csv
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from apps.registry.models import Agency, OrvConclusion


class Command(BaseCommand):
    help = (
        "Import ОРВ conclusions from a CSV file. Columns: agency,project_ref,date,outcome,source_url "
        "(date = YYYY-MM-DD, outcome = positive|negative). There is NO scraper on purpose: where the data "
        "may be taken from automatically is an open question (see AGENTS.md)."
    )

    def add_arguments(self, parser):
        parser.add_argument("csv_path")

    def handle(self, csv_path, *args, **options):
        created = 0
        with open(csv_path, newline="", encoding="utf-8") as fh:
            for n, row in enumerate(csv.DictReader(fh), start=2):
                try:
                    outcome = row["outcome"].strip()
                    if outcome not in ("positive", "negative"):
                        raise ValueError(f"unknown outcome {outcome!r}")
                    name = row["agency"].strip()
                    agency, _ = Agency.objects.get_or_create(name=name, defaults={"slug": slugify(name, allow_unicode=True)})
                    _, was_new = OrvConclusion.objects.update_or_create(
                        agency=agency, project_ref=row["project_ref"].strip(),
                        defaults={"date": date.fromisoformat(row["date"].strip()), "outcome": outcome,
                                  "source_url": row["source_url"].strip()})
                    created += int(was_new)
                except (KeyError, ValueError) as exc:
                    raise CommandError(f"Row {n}: {exc}")
        self.stdout.write(f"Imported. New rows: {created}")
