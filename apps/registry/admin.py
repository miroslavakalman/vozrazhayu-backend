from django.contrib import admin

from .models import Agency, OrvConclusion

admin.site.register(Agency)


@admin.register(OrvConclusion)
class OrvConclusionAdmin(admin.ModelAdmin):
    list_display = ("agency", "project_ref", "date", "outcome")
    list_filter = ("outcome", "agency")
