from django.db import models


class Agency(models.Model):
    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class OrvConclusion(models.Model):
    """One published regulatory-impact-assessment (ОРВ) conclusion about a draft act of an agency."""

    class Outcome(models.TextChoices):
        POSITIVE = "positive", "Положительное"
        NEGATIVE = "negative", "Отрицательное"

    agency = models.ForeignKey(Agency, on_delete=models.CASCADE, related_name="conclusions")
    project_ref = models.CharField("Идентификатор проекта на источнике", max_length=120)
    date = models.DateField()
    outcome = models.CharField(max_length=10, choices=Outcome.choices)
    source_url = models.URLField()
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("agency", "project_ref")]
        indexes = [models.Index(fields=["date"])]
