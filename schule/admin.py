"""Django-Admin für das Schulbüro (Rolle verwaltung, Konto mit is_staff)."""

from django.contrib import admin

from .models import Lerngruppe, Schueler


@admin.register(Lerngruppe)
class LerngruppeAdmin(admin.ModelAdmin[Lerngruppe]):
    list_display = ("name",)
    search_fields = ("name",)
    filter_horizontal = ("lehrkraefte",)


@admin.register(Schueler)
class SchuelerAdmin(admin.ModelAdmin[Schueler]):
    list_display = ("nachname", "vorname", "lerngruppe")
    list_filter = ("lerngruppe",)
    search_fields = ("nachname", "vorname")
