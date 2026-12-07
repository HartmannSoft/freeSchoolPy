"""Fachliche Tests für Schüler:innen, Rollen und Rechte-Hilfsfunktionen."""

from io import StringIO

import pytest
from django.contrib.auth.models import AnonymousUser, Group
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from konten.models import Benutzer
from schule.models import Lerngruppe, Schueler
from schule.rechte import (
    ALLE_ROLLEN,
    LEHRKRAFT,
    VERWALTUNG,
    bearbeitbare_schueler,
    hat_rolle,
    rolle_erforderlich,
    sichtbare_schueler,
)

from .conftest import Welt


def _eigener(welt: Welt) -> Schueler:
    objekt = welt.objekte["schueler"][0]
    assert isinstance(objekt, Schueler)
    return objekt


def _fremder(welt: Welt) -> Schueler:
    objekt = welt.objekte["schueler"][1]
    assert isinstance(objekt, Schueler)
    return objekt


def _konto(welt: Welt, rolle: str) -> Benutzer:
    benutzer = welt.benutzer[rolle]
    assert benutzer is not None
    return benutzer


# --- Bearbeiten -------------------------------------------------------------


def test_verwaltung_kann_schueler_aendern(testwelt: Welt, client: Client) -> None:
    schueler = _fremder(testwelt)
    client.force_login(_konto(testwelt, "verwaltung"))
    antwort = client.post(
        reverse("schule:schueler_bearbeiten", kwargs={"pk": schueler.pk}),
        {"vorname": "Frida", "nachname": "Fremdling", "lerngruppe": schueler.lerngruppe.pk},
    )
    assert antwort.status_code == 302
    assert antwort["Location"] == reverse("schule:schueler_detail", kwargs={"pk": schueler.pk})
    schueler.refresh_from_db()
    assert schueler.vorname == "Frida"


def test_ungueltige_eingabe_aendert_nichts(testwelt: Welt, client: Client) -> None:
    schueler = _eigener(testwelt)
    client.force_login(_konto(testwelt, "verwaltung"))
    antwort = client.post(
        reverse("schule:schueler_bearbeiten", kwargs={"pk": schueler.pk}),
        {"vorname": "", "nachname": "X", "lerngruppe": schueler.lerngruppe.pk},
    )
    assert antwort.status_code == 200
    schueler.refresh_from_db()
    assert schueler.vorname == "Erika"


@pytest.mark.parametrize("rolle", ["lehrkraft", "schulleitung", "ohne_rolle"])
def test_andere_rollen_koennen_nichts_aendern(rolle: str, testwelt: Welt, client: Client) -> None:
    schueler = _eigener(testwelt)
    client.force_login(_konto(testwelt, rolle))
    antwort = client.post(
        reverse("schule:schueler_bearbeiten", kwargs={"pk": schueler.pk}),
        {"vorname": "Geändert", "nachname": "X", "lerngruppe": schueler.lerngruppe.pk},
    )
    assert antwort.status_code == 403
    schueler.refresh_from_db()
    assert schueler.vorname == "Erika"


@pytest.mark.parametrize(("rolle", "sieht_link"), [("verwaltung", True), ("schulleitung", False)])
def test_bearbeiten_link_nur_fuer_verwaltung(
    rolle: str, sieht_link: bool, testwelt: Welt, client: Client
) -> None:
    schueler = _eigener(testwelt)
    client.force_login(_konto(testwelt, rolle))
    antwort = client.get(reverse("schule:schueler_detail", kwargs={"pk": schueler.pk}))
    link = reverse("schule:schueler_bearbeiten", kwargs={"pk": schueler.pk})
    assert (link in antwort.content.decode()) is sieht_link


# --- Rechte-Hilfsfunktionen ---------------------------------------------------


def test_deaktiviertes_konto_hat_keine_rolle(testwelt: Welt) -> None:
    benutzer = _konto(testwelt, "verwaltung")
    benutzer.is_active = False
    assert not hat_rolle(benutzer, VERWALTUNG)
    assert not sichtbare_schueler(benutzer).exists()
    assert not bearbeitbare_schueler(benutzer).exists()


def test_anonym_und_fremde_objekte_haben_keine_rolle() -> None:
    assert not hat_rolle(AnonymousUser(), *ALLE_ROLLEN)
    assert not hat_rolle(object(), *ALLE_ROLLEN)

    class OhneGruppen:
        is_authenticated = True
        is_active = True

    assert not hat_rolle(OhneGruppen(), *ALLE_ROLLEN)


def test_ohne_anmelde_oder_aktiv_merkmal_keine_rolle(testwelt: Welt) -> None:
    """Fehlt is_authenticated oder is_active, gilt das immer als 'nein'."""
    echte_gruppen = _konto(testwelt, "verwaltung").groups

    class OhneAnmeldung:
        is_active = True
        groups = echte_gruppen

    class OhneAktiv:
        is_authenticated = True
        groups = echte_gruppen

    assert not hat_rolle(OhneAnmeldung(), VERWALTUNG)
    assert not hat_rolle(OhneAktiv(), VERWALTUNG)


def test_ohne_rolle_sieht_nichts_auch_wenn_als_lehrkraft_eingetragen(testwelt: Welt) -> None:
    """Zweite Sicherheitsebene: Eintrag in einer Lerngruppe allein gibt keine Rechte."""
    ohne_rolle = _konto(testwelt, "ohne_rolle")
    _eigener(testwelt).lerngruppe.lehrkraefte.add(ohne_rolle)
    assert not sichtbare_schueler(ohne_rolle).exists()
    assert not bearbeitbare_schueler(ohne_rolle).exists()


def test_lehrkraft_sieht_nur_eigene_lerngruppe(testwelt: Welt) -> None:
    lehrkraft = _konto(testwelt, "lehrkraft")
    assert list(sichtbare_schueler(lehrkraft)) == [_eigener(testwelt)]


def test_lehrkraft_in_zwei_gruppen_sieht_niemanden_doppelt(testwelt: Welt) -> None:
    lehrkraft = _konto(testwelt, "lehrkraft")
    _fremder(testwelt).lerngruppe.lehrkraefte.add(lehrkraft)
    andere = Lerngruppe.objects.create(name="Lerngruppe Igel")
    andere.lehrkraefte.add(lehrkraft)
    Schueler.objects.create(vorname="Ida", nachname="Igel", lerngruppe=andere)
    ids = list(sichtbare_schueler(lehrkraft).values_list("pk", flat=True))
    assert len(ids) == len(set(ids)) == 3


@pytest.mark.parametrize(
    ("rollen", "meldung"),
    [
        ((), "Ungültige Rollen: keine angegeben"),
        (("hausmeister",), r"Ungültige Rollen: \['hausmeister'\]"),
        ((VERWALTUNG, "gast"), r"Ungültige Rollen: \['gast'\]"),
    ],
)
def test_rolle_erforderlich_lehnt_ungueltige_rollen_ab(
    rollen: tuple[str, ...], meldung: str
) -> None:
    with pytest.raises(ValueError, match=meldung):
        rolle_erforderlich(*rollen)


# --- Rollen einrichten ----------------------------------------------------------


@pytest.mark.django_db
def test_rollen_einrichten_ist_wiederholbar() -> None:
    ausgabe = StringIO()
    call_command("rollen_einrichten", stdout=ausgabe)
    call_command("rollen_einrichten", verbosity=0)
    assert "Rollen eingerichtet: verwaltung, lehrkraft, schulleitung" in ausgabe.getvalue()
    assert set(Group.objects.values_list("name", flat=True)) == set(ALLE_ROLLEN)
    verwaltung = Group.objects.get(name=VERWALTUNG)
    assert verwaltung.permissions.count() == 6
    assert not verwaltung.permissions.filter(codename__startswith="delete_").exists()
    assert Group.objects.get(name=LEHRKRAFT).permissions.count() == 0


# --- Darstellung ------------------------------------------------------------------


@pytest.mark.django_db
def test_textdarstellungen() -> None:
    gruppe = Lerngruppe.objects.create(name="Lerngruppe Dachs")
    schueler = Schueler.objects.create(vorname="Dana", nachname="Dachs", lerngruppe=gruppe)
    assert str(gruppe) == "Lerngruppe Dachs"
    assert str(schueler) == "Dachs, Dana"
    assert str(Benutzer(username="kuerzel")) == "kuerzel"
    assert str(Benutzer(username="k", first_name="Kim", last_name="Kern")) == "Kim Kern"
