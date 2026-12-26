from typing import ClassVar

from django import forms
from django.contrib import admin, messages

from .models import Act, Argument, AuditLog
from .services import TransitionError, transition
from .workflow import STAGE_ORDER, Stage


class ArgumentInline(admin.TabularInline):
    model = Argument
    extra = 1
    verbose_name = "аргумент"
    verbose_name_plural = "Аргументы"
    fields = ("position", "title", "plain_text", "letter_text", "basis")


class ActAdminForm(forms.ModelForm):
    class Meta:
        model = Act
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            field = self.fields["similar_acts"]
            field.queryset = field.queryset.exclude(pk=self.instance.pk)


def _move(modeladmin, request, queryset, step, use_note_as_comment):
    for act in queryset:
        idx = STAGE_ORDER.index(Stage(act.stage)) + step
        if not 0 <= idx < len(STAGE_ORDER):
            modeladmin.message_user(request, f"«{act}»: дальше двигать некуда", messages.WARNING)
            continue
        try:
            transition(act, STAGE_ORDER[idx].value, request.user, act.note if use_note_as_comment else "")
            modeladmin.message_user(request, f"«{act}»: переведён на этап {STAGE_ORDER[idx].value}", messages.SUCCESS)
        except TransitionError as exc:
            modeladmin.message_user(request, f"«{act}»: нельзя. " + " | ".join(exc.errors), messages.ERROR)


@admin.action(description="Передать на следующий этап")
def advance(modeladmin, request, queryset):
    _move(modeladmin, request, queryset, +1, False)


@admin.action(description="Вернуть на предыдущий этап (причина берётся из поля «Заметка»)")
def send_back(modeladmin, request, queryset):
    _move(modeladmin, request, queryset, -1, True)


@admin.register(Act)
class ActAdmin(admin.ModelAdmin):
    form = ActAdminForm
    list_display = ("title", "kind", "topic", "stage_step", "stage", "assignee", "due", "source_checked_at")
    list_filter = ("stage", "kind", "topic", "stage_step", "assignee")
    search_fields = ("title", "number", "topic", "slug")
    prepopulated_fields: ClassVar = {"slug": ("title",)}
    readonly_fields = ("stage", "stage_date", "published_at", "created_at", "updated_at")
    inlines: ClassVar = [ArgumentInline]
    actions: ClassVar = [advance, send_back]
    filter_horizontal = ("similar_acts",)
    save_on_top = True
    fieldsets = (
        ("Основное", {
            "fields": ("title", "slug", "kind", "official_title", "number", "topic", "adopting_body"),
        }),
        ("Краткое объяснение", {
            "fields": (
                "lead",
                ("tldr_what", "tldr_who", "tldr_next"),
                "unknowns",
            ),
        }),
        ("Изменения и последствия", {
            "fields": (
                "stage_step", "stage_label", "stage_date", "effective_date",
                "discussion_deadline", "before_after", "money", "roles",
            ),
        }),
        ("Навигация карточки", {
            "fields": ("similar_acts",),
            "description": "Выберите опубликованные акты по близкой теме. Черновики не показываются на сайте.",
        }),
        ("Адресат и источники", {
            "fields": ("destination", "source_url", "source_checked_at", "sources", "telegram_post"),
            "description": "Карточки законопроектов СОЗД из списка источников автоматически отображаются на сайте отдельными плашками.",
        }),
        ("Проверка перед публикацией", {
            "fields": (
                "check_1",
                "check_2",
                "check_3",
                "check_4",
                "check_5",
                "check_6",
                "check_7",
                "check_8",
            ),
        }),
        ("Редакционный процесс", {
            "fields": ("stage", "assignee", "due", "note", "published_at", "created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "act", "actor", "from_stage", "to_stage")
    list_filter = ("to_stage",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
