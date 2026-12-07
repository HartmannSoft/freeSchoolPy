"""Prüft Sicherheits-Header und die Produktions-Einstellungen."""

import importlib
import sys
from types import ModuleType

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import Client
from django.urls import reverse

from .conftest import Welt

GUELTIGE_UMGEBUNG = {
    "DJANGO_SECRET_KEY": "x" * 60,
    "DJANGO_ALLOWED_HOSTS": "verwaltung.beispiel-schule.de",
    "POSTGRES_DB": "schule",
}


def _lade_prod(monkeypatch: pytest.MonkeyPatch, **umgebung: str) -> ModuleType:
    for name in ("DJANGO_SECRET_KEY", "DJANGO_ALLOWED_HOSTS", "POSTGRES_DB"):
        monkeypatch.delenv(name, raising=False)
    for name, wert in umgebung.items():
        monkeypatch.setenv(name, wert)
    sys.modules.pop("config.settings.prod", None)
    try:
        return importlib.import_module("config.settings.prod")
    finally:
        sys.modules.pop("config.settings.prod", None)


# --- Header jeder Antwort ---------------------------------------------------


def test_sicherheits_header_auf_anmeldeseite(client: Client) -> None:
    antwort = client.get(reverse("login"))
    assert antwort["Content-Security-Policy"] == settings.CONTENT_SECURITY_POLICY
    assert "script-src 'self'" in antwort["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in antwort["Content-Security-Policy"]
    assert antwort["X-Frame-Options"] == "DENY"
    assert antwort["X-Content-Type-Options"] == "nosniff"
    assert antwort["Referrer-Policy"] == "same-origin"
    assert antwort["Permissions-Policy"] == ("camera=(), microphone=(), geolocation=(), payment=()")


def test_angemeldete_seiten_werden_nicht_zwischengespeichert(
    testwelt: Welt, client: Client
) -> None:
    benutzer = testwelt.benutzer["verwaltung"]
    assert benutzer is not None
    client.force_login(benutzer)
    antwort = client.get(reverse("schule:schueler_liste"))
    assert antwort["Cache-Control"] == "no-store"


def test_cookies_sind_geschuetzt() -> None:
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.CSRF_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_AGE <= 8 * 60 * 60
    assert "django.contrib.auth.middleware.LoginRequiredMiddleware" in settings.MIDDLEWARE


# --- Produktions-Einstellungen ------------------------------------------------


def test_produktion_ist_gehaertet(monkeypatch: pytest.MonkeyPatch) -> None:
    prod = _lade_prod(monkeypatch, **GUELTIGE_UMGEBUNG)
    assert prod.DEBUG is False
    assert prod.ALLOWED_HOSTS == ["verwaltung.beispiel-schule.de"]
    assert prod.CSRF_TRUSTED_ORIGINS == ["https://verwaltung.beispiel-schule.de"]
    assert prod.SECURE_SSL_REDIRECT is True
    assert prod.SESSION_COOKIE_SECURE is True
    assert prod.CSRF_COOKIE_SECURE is True
    assert prod.SECURE_HSTS_SECONDS >= 365 * 24 * 60 * 60
    assert prod.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"
    assert prod.SILENCED_SYSTEM_CHECKS == ["security.W021"]


@pytest.mark.parametrize(
    ("aenderung", "meldung"),
    [
        ({"DJANGO_SECRET_KEY": ""}, "DJANGO_SECRET_KEY fehlt"),
        ({"DJANGO_SECRET_KEY": "zu-kurz"}, "mindestens 50 Zeichen"),
        ({"DJANGO_ALLOWED_HOSTS": ""}, "DJANGO_ALLOWED_HOSTS fehlt"),
        ({"DJANGO_ALLOWED_HOSTS": "a.de,*"}, "kein '\\*'"),
        ({"POSTGRES_DB": ""}, "POSTGRES_DB fehlt"),
    ],
)
def test_produktion_startet_nicht_mit_unsicherer_umgebung(
    monkeypatch: pytest.MonkeyPatch, aenderung: dict[str, str], meldung: str
) -> None:
    umgebung = {**GUELTIGE_UMGEBUNG, **aenderung}
    with pytest.raises(ImproperlyConfigured, match=meldung):
        _lade_prod(monkeypatch, **{k: v for k, v in umgebung.items() if v})
