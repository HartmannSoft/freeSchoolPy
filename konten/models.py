"""Benutzerkonten.

Ein eigenes Benutzermodell von Anfang an, damit spätere Erweiterungen
(z. B. Pflicht-2FA) ohne schwierige Datenbank-Umbauten möglich sind.
"""

from django.contrib.auth.models import AbstractUser


class Benutzer(AbstractUser):
    """Ein Konto für Schulbüro, Lehrkräfte oder Schulleitung.

    Die Rolle ergibt sich aus der Gruppenzugehörigkeit (siehe schule/rechte.py).
    """

    class Meta:
        verbose_name = "Benutzer"
        verbose_name_plural = "Benutzer"

    def __str__(self) -> str:
        return self.get_full_name() or self.username
