from django.conf import settings
from django.db import models

from .workflow import CHECKLIST, Kind, Stage


class Act(models.Model):
    """One analysed act. Content fields follow docs/analysis-template; workflow fields are internal."""

    class KindChoices(models.TextChoices):
        DISCUSSED = Kind.DISCUSSED.value, "Обсуждается сейчас"
        ENACTED = Kind.ENACTED.value, "Уже принят"

    class StageChoices(models.TextChoices):
        DRAFT = Stage.DRAFT.value, "Черновик"
        TONE_REVIEW = Stage.TONE_REVIEW.value, "Проверка тона"
        LEGAL_REVIEW = Stage.LEGAL_REVIEW.value, "Проверка юриста"
        READY = Stage.READY.value, "К публикации"
        PUBLISHED = Stage.PUBLISHED.value, "Опубликован"

    class StageStepChoices(models.IntegerChoices):
        INTRODUCED = 0, "Внесён"
        FIRST_READING = 1, "1-е чтение"
        AMENDMENTS = 2, "Поправки"
        SECOND_THIRD_READINGS = 3, "2-е и 3-е чтения"
        FEDERATION_COUNCIL = 4, "Совет Федерации и подпись"
        IN_FORCE = 5, "Вступление в силу"

    # --- public content ---
    slug = models.SlugField(unique=True)
    title = models.CharField("Заголовок", max_length=160)
    official_title = models.TextField("Официальное название", blank=True)
    kind = models.CharField(max_length=16, choices=KindChoices.choices, default=KindChoices.DISCUSSED)
    number = models.CharField("Номер", max_length=64, blank=True)
    topic = models.CharField("Тема", max_length=80, blank=True)
    adopting_body = models.CharField("Кто принял или внёс", max_length=200, blank=True)
    similar_acts = models.ManyToManyField(
        "self",
        verbose_name="Похожие акты",
        symmetrical=False,
        blank=True,
        related_name="similar_to",
    )
    stage_step = models.PositiveSmallIntegerField(
        "Этап законопроекта",
        choices=StageStepChoices.choices,
        null=True,
        blank=True,
        help_text="Шаг публичной шкалы движения законопроекта; независим от редакционного этапа ниже.",
    )
    stage_label = models.CharField("Стадия акта (текст)", max_length=120, blank=True)
    stage_date = models.DateField("Дата стадии", null=True, blank=True)
    effective_date = models.DateField("Дата вступления в силу", null=True, blank=True)
    discussion_deadline = models.DateField("Срок обсуждения", null=True, blank=True)
    lead = models.TextField("Лид", max_length=400, blank=True)
    tldr_what = models.CharField("Что вводится", max_length=200, blank=True)
    tldr_who = models.CharField("Кого касается", max_length=200, blank=True)
    tldr_next = models.CharField("Что дальше", max_length=200, blank=True)
    before_after = models.JSONField("Было / Станет", default=list, blank=True,
                                    help_text='[{"before": "", "after": "", "where": "ст. 1 п. 2"}]')
    money = models.JSONField("Деньги", default=list, blank=True,
                             help_text='[{"who": "", "for": "", "amount": "", "repeat": "", "where": ""}]')
    roles = models.JSONField("Что это значит для вас", default=list, blank=True,
                             help_text='[{"role": "", "changes": "", "todo": "", "when": ""}]')
    unknowns = models.TextField("Что мы не знаем", blank=True)
    destination = models.JSONField("Куда отправить", default=dict, blank=True,
                                   help_text='{"addressee": "", "channel": "", "answer_deadline": ""}')
    sources = models.JSONField("Источники", default=list, blank=True,
                               help_text='[{"title": "", "url": "", "accessed": "2026-01-31"}]')
    source_url = models.URLField("Первоисточник", blank=True)
    source_checked_at = models.DateField("Дата сверки с первоисточником", null=True, blank=True)
    telegram_post = models.TextField("Пост для Telegram", max_length=600, blank=True)

    # --- checklist (explicit fields: friendlier in the admin than a JSON list) ---
    check_1 = models.BooleanField(CHECKLIST[0], default=False)
    check_2 = models.BooleanField(CHECKLIST[1], default=False)
    check_3 = models.BooleanField(CHECKLIST[2], default=False)
    check_4 = models.BooleanField(CHECKLIST[3], default=False)
    check_5 = models.BooleanField(CHECKLIST[4], default=False)
    check_6 = models.BooleanField(CHECKLIST[5], default=False)
    check_7 = models.BooleanField(CHECKLIST[6], default=False)
    check_8 = models.BooleanField(CHECKLIST[7], default=False)

    # --- internal workflow ---
    stage = models.CharField(max_length=16, choices=StageChoices.choices, default=StageChoices.DRAFT, db_index=True)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="assigned_acts")
    due = models.DateField("Срок задачи", null=True, blank=True)
    note = models.TextField("Заметка / комментарий к возврату", blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "акт"
        verbose_name_plural = "акты"

    def __str__(self):
        return self.title

    @property
    def checks(self):
        return tuple(getattr(self, f"check_{i}") for i in range(1, 9))


class Argument(models.Model):
    act = models.ForeignKey(Act, on_delete=models.CASCADE, related_name="arguments")
    position = models.PositiveSmallIntegerField(default=0)
    title = models.CharField("Название простыми словами", max_length=80)
    plain_text = models.CharField("Пояснение", max_length=200)
    letter_text = models.TextField("Формулировка для письма (начинается с «Прошу…»)")
    basis = models.CharField("На что опирается (пункт акта или норма)", max_length=300)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "аргумент"
        verbose_name_plural = "аргументы"

    def __str__(self):
        return self.title


class AuditLog(models.Model):
    """Append-only history of stage transitions. Never edited, never deleted through the app."""

    act = models.ForeignKey(Act, on_delete=models.PROTECT, related_name="audit")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    from_stage = models.CharField(max_length=16)
    to_stage = models.CharField(max_length=16)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise RuntimeError("AuditLog is append-only")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("AuditLog is append-only")
