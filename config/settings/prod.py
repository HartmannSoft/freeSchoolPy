"""Einstellungen für den Produktionsbetrieb.

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).

Alle Geheimnisse kommen aus Umgebungsvariablen. Fehlt eine, startet die
Anwendung nicht (lieber kein Betrieb als unsicherer Betrieb).
"""

import os

from django.core.exceptions import ImproperlyConfigured

from .base import *


def _pflicht(name: str) -> str:
    wert = os.environ.get(name, "").strip()
    if not wert:
        raise ImproperlyConfigured(f"Umgebungsvariable {name} fehlt.")
    return wert


DEBUG = False

SECRET_KEY = _pflicht("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY muss mindestens 50 Zeichen lang sein.")

ALLOWED_HOSTS = [h.strip() for h in _pflicht("DJANGO_ALLOWED_HOSTS").split(",") if h.strip()]
if "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("ALLOWED_HOSTS darf kein '*' enthalten.")

CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS]

# Produktion läuft ausschließlich mit PostgreSQL.
_pflicht("POSTGRES_DB")
DATABASES = datenbank_aus_umgebung()

# --- HTTPS erzwingen -------------------------------------------------------
# Die Anwendung läuft hinter einem Reverse-Proxy (z. B. Caddy oder nginx),
# der TLS beendet und den Header X-Forwarded-Proto setzt.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# HSTS-Preload ist eine Entscheidung über die ganze Domain (inkl. aller
# Subdomains der Schule) und lässt sich kaum zurücknehmen. Deshalb bewusst
# nicht gesetzt und die zugehörige Warnung ausgeblendet.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
