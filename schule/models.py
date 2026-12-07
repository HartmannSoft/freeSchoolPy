"""Datenmodell der Schulverwaltung (Startumfang: Lerngruppen und Schüler:innen).

Grundsatz Datensparsamkeit: Nur Felder anlegen, die eine schriftliche
Anforderung in docs/anforderungen/ ausdrücklich verlangt.
"""

from django.conf import settings
from django.db import models


class Lerngruppe(models.Model):
    name = models.CharField("Name", max_length=100, unique=True)
    lehrkraefte = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="Lehrkräfte",
        related_name="lerngruppen",
        blank=True,
    )

    class Meta:
        ordering = ("name",)
        verbose_name = "Lerngruppe"
        verbose_name_plural = "Lerngruppen"

    def __str__(self) -> str:
        return self.name


class Schueler(models.Model):
    vorname = models.CharField("Vorname", max_length=100)
    nachname = models.CharField("Nachname", max_length=100)
    lerngruppe = models.ForeignKey(
        Lerngruppe,
        verbose_name="Lerngruppe",
        related_name="schueler",
        on_delete=models.PROTECT,
    )

    class Meta:
        ordering = ("nachname", "vorname")
        verbose_name = "Schüler:in"
        verbose_name_plural = "Schüler:innen"

    def __str__(self) -> str:
        return f"{self.nachname}, {self.vorname}"
