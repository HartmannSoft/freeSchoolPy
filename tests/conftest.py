"""Gemeinsame Test-Fixtures.

Nur erfundene Testdaten. Echte Namen oder Daten von Schüler:innen sind verboten.

Wer ein neues Datenmodell mit Zugriffsbeschränkung anlegt, MUSS hier in
testwelt() ein Paar (eigenes, fremdes) Objekt ergänzen, damit die
Rechte-Matrix es prüfen kann.
"""

from dataclasses import dataclass

import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db.models import Model

from konten.models import Benutzer
from schule.models import Lerngruppe, Schueler
from schule.rechte import LEHRKRAFT, SCHULLEITUNG, VERWALTUNG


@dataclass(frozen=True)
class Welt:
    """Testkonten pro Rolle und Objektpaare (eigenes, fremdes) pro Objektart."""

    benutzer: dict[str, Benutzer | None]
    objekte: dict[str, tuple[Model, Model]]


def _konto(name: str, rolle: str | None = None, *, admin_zugang: bool = False) -> Benutzer:
    benutzer = Benutzer.objects.create_user(
        username=name, password="ein-langes-test-passwort-123", is_staff=admin_zugang
    )
    if rolle:
        benutzer.groups.add(Group.objects.get(name=rolle))
    return benutzer


@pytest.fixture
def testwelt(db: None) -> Welt:
    call_command("rollen_einrichten", verbosity=0)

    lehrkraft = _konto("test-lehrkraft", LEHRKRAFT)
    benutzer: dict[str, Benutzer | None] = {
        "anonym": None,
        "ohne_rolle": _konto("test-ohne-rolle"),
        "lehrkraft": lehrkraft,
        "verwaltung": _konto("test-verwaltung", VERWALTUNG, admin_zugang=True),
        "schulleitung": _konto("test-schulleitung", SCHULLEITUNG),
    }

    eigene_gruppe = Lerngruppe.objects.create(name="Lerngruppe Eule")
    eigene_gruppe.lehrkraefte.add(lehrkraft)
    fremde_gruppe = Lerngruppe.objects.create(name="Lerngruppe Fuchs")

    eigener = Schueler.objects.create(
        vorname="Erika", nachname="Eigenmann", lerngruppe=eigene_gruppe
    )
    fremder = Schueler.objects.create(
        vorname="Fritz", nachname="Fremdling", lerngruppe=fremde_gruppe
    )

    return Welt(benutzer=benutzer, objekte={"schueler": (eigener, fremder)})
