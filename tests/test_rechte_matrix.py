"""Automatische Rechte-Tests aus security/rechte-matrix.toml.

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).

Was hier geprüft wird:
1. Die Matrix ist vollständig und korrekt aufgebaut.
2. JEDE benannte URL des Projekts steht in der Matrix (keine vergessene Seite).
3. Öffentliche Seiten (ohne Anmeldung) im Code und in der Matrix sind identisch.
4. Für JEDE Kombination aus Seite und Rolle verhält sich die Anwendung genau
   so, wie die Matrix es verlangt - inklusive eigener/fremder Datensätze.
"""

import tomllib
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

import pytest
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver, reverse
from django.utils.html import escape

from schule.rechte import ALLE_ROLLEN

from .conftest import Welt

if TYPE_CHECKING:
    from django.test.client import _MonkeyPatchedWSGIResponse as Antwort

MATRIX_PFAD = Path(__file__).resolve().parent.parent / "security" / "rechte-matrix.toml"
ROLLEN = ("anonym", "ohne_rolle", *ALLE_ROLLEN)
WERTE = {"ja", "nein", "eigene", "anmelden"}
ARTEN = {"seite", "liste", "detail"}
METHODEN = {"GET", "POST"}
PFLICHTFELDER = {"url", "beschreibung", "art", "methode", *ROLLEN}
ERLAUBTE_FELDER = {*PFLICHTFELDER, "objekt"}
BEKANNTE_OBJEKTE = {"schueler"}

with MATRIX_PFAD.open("rb") as _datei:
    MATRIX: dict[str, Any] = tomllib.load(_datei)

EINTRAEGE: list[dict[str, str]] = MATRIX.get("seite", [])
AUSGENOMMEN: set[str] = set(MATRIX.get("ausgenommene_namensraeume", []))


# --- Hilfsfunktionen --------------------------------------------------------


def _alle_urls() -> Iterator[tuple[str, Callable[..., Any] | None]]:
    """Liefert (Name, View) für jede URL; unbenannte URLs als '<unbenannt: …>'."""

    def durchlaufe(
        muster: list[URLPattern | URLResolver], namensraum: str
    ) -> Iterator[tuple[str, Callable[..., Any] | None]]:
        for eintrag in muster:
            if isinstance(eintrag, URLResolver):
                ns = eintrag.namespace or ""
                if ns in AUSGENOMMEN:
                    continue
                neuer_raum = f"{namensraum}{ns}:" if ns else namensraum
                yield from durchlaufe(eintrag.url_patterns, neuer_raum)
            elif eintrag.name:
                yield f"{namensraum}{eintrag.name}", eintrag.callback
            else:
                yield f"<unbenannt: {eintrag.pattern}>", None

    yield from durchlaufe(get_resolver().url_patterns, "")


def _ziel(antwort: "Antwort") -> str:
    return urlparse(antwort.get("Location", "")).path


def _anmelde_pfade() -> set[str]:
    return {reverse("login"), reverse("admin:login")}


def _ist_anmelde_umleitung(antwort: "Antwort") -> bool:
    return antwort.status_code == 302 and _ziel(antwort) in _anmelde_pfade()


def _ist_erlaubt(antwort: "Antwort", angemeldet: bool) -> bool:
    if antwort.status_code == 200:
        return True
    if antwort.status_code == 302:
        if not angemeldet:
            return not _ist_anmelde_umleitung(antwort)
        return _ziel(antwort) != reverse("admin:login")
    return False


def _ist_verboten(antwort: "Antwort", angemeldet: bool) -> bool:
    if antwort.status_code in (403, 404, 405):
        return True
    return angemeldet and antwort.status_code == 302 and _ziel(antwort) == reverse("admin:login")


def _aufruf(client: Client, methode: str, url: str) -> "Antwort":
    if methode == "POST":
        return client.post(url, data={})
    return client.get(url)


def _pruefe(antwort: "Antwort", erwartet: str, angemeldet: bool, wo: str) -> None:
    status = f"{wo}: Status {antwort.status_code}, Ziel '{_ziel(antwort)}'"
    if erwartet == "ja":
        assert _ist_erlaubt(antwort, angemeldet), f"Sollte ERLAUBT sein. {status}"
    elif erwartet == "nein":
        assert _ist_verboten(antwort, angemeldet), f"Sollte VERBOTEN sein. {status}"
    else:
        assert erwartet == "anmelden", f"Unbekannter Wert {erwartet!r}"
        assert _ist_anmelde_umleitung(antwort), f"Sollte zur ANMELDUNG umleiten. {status}"


# --- 1. Aufbau der Matrix ---------------------------------------------------


def test_matrix_ist_gueltig() -> None:
    fehler: list[str] = []
    gesehen: set[tuple[str, str]] = set()
    if not EINTRAEGE:
        fehler.append("Die Matrix enthält keine Einträge.")
    for nr, e in enumerate(EINTRAEGE, start=1):
        wo = f"Eintrag {nr} ({e.get('url', '?')})"
        if fehlend := PFLICHTFELDER - e.keys():
            fehler.append(f"{wo}: Pflichtfelder fehlen: {sorted(fehlend)}")
            continue
        if unbekannt := e.keys() - ERLAUBTE_FELDER:
            fehler.append(f"{wo}: Unbekannte Felder: {sorted(unbekannt)}")
        if e["art"] not in ARTEN:
            fehler.append(f"{wo}: Ungültige art {e['art']!r}")
        if e["methode"] not in METHODEN:
            fehler.append(f"{wo}: Ungültige methode {e['methode']!r}")
        if not e["beschreibung"].strip():
            fehler.append(f"{wo}: Beschreibung fehlt")
        if (e["url"], e["methode"]) in gesehen:
            fehler.append(f"{wo}: doppelt eingetragen")
        gesehen.add((e["url"], e["methode"]))
        if e["art"] in {"liste", "detail"} and e.get("objekt") not in BEKANNTE_OBJEKTE:
            fehler.append(f"{wo}: objekt fehlt oder ist unbekannt")
        if e["anonym"] not in {"ja", "anmelden"}:
            fehler.append(f"{wo}: anonym darf nur 'ja' oder 'anmelden' sein")
        for rolle in ROLLEN:
            wert = e[rolle]
            if wert not in WERTE:
                fehler.append(f"{wo}: {rolle} hat ungültigen Wert {wert!r}")
            if wert == "anmelden" and rolle != "anonym":
                fehler.append(f"{wo}: 'anmelden' ist nur für anonym erlaubt")
            if wert == "eigene" and e["art"] == "seite":
                fehler.append(f"{wo}: 'eigene' geht nur bei liste/detail")
    assert not fehler, "Fehler in der Rechte-Matrix:\n" + "\n".join(fehler)


# --- 2. Vollständigkeit -----------------------------------------------------


def test_jede_url_steht_in_der_matrix() -> None:
    im_code = {name for name, _ in _alle_urls()}
    in_matrix = {e["url"] for e in EINTRAEGE}
    fehlend = sorted(im_code - in_matrix)
    assert not fehlend, (
        "Diese URLs fehlen in security/rechte-matrix.toml (oder haben keinen Namen):\n"
        + "\n".join(fehlend)
    )


def test_matrix_enthaelt_nur_existierende_urls() -> None:
    im_code = {name for name, _ in _alle_urls()}
    veraltet = sorted(
        e["url"]
        for e in EINTRAEGE
        if e["url"].split(":")[0] not in AUSGENOMMEN and e["url"] not in im_code
    )
    assert not veraltet, "Diese Matrix-Einträge gibt es im Code nicht:\n" + "\n".join(veraltet)


# --- 3. Öffentliche Seiten --------------------------------------------------


def test_oeffentliche_seiten_stimmen_mit_matrix_ueberein() -> None:
    im_code = {
        name
        for name, view in _alle_urls()
        if view is not None and getattr(view, "login_required", True) is False
    }
    in_matrix = {e["url"] for e in EINTRAEGE if e["anonym"] == "ja"}
    assert im_code == in_matrix, (
        "Öffentliche Seiten (ohne Anmeldung) weichen ab.\n"
        f"Im Code öffentlich: {sorted(im_code)}\n"
        f"In der Matrix öffentlich: {sorted(in_matrix)}"
    )


def test_matrix_spalten_entsprechen_den_rollen_im_code() -> None:
    assert set(ROLLEN) - {"anonym", "ohne_rolle"} == set(ALLE_ROLLEN)


# --- 4. Jede Kombination aus Seite und Rolle --------------------------------


def _faelle() -> Iterator[Any]:
    for e in EINTRAEGE:
        for rolle in ROLLEN:
            yield pytest.param(e, rolle, id=f"{e['methode']} {e['url']} als {rolle}")


@pytest.mark.parametrize(("eintrag", "rolle"), list(_faelle()))
def test_rechte(eintrag: dict[str, str], rolle: str, testwelt: Welt, client: Client) -> None:
    erwartet = eintrag[rolle]
    benutzer = testwelt.benutzer[rolle]
    angemeldet = benutzer is not None
    if benutzer is not None:
        client.force_login(benutzer)
    methode, art = eintrag["methode"], eintrag["art"]

    if art == "seite":
        antwort = _aufruf(client, methode, reverse(eintrag["url"]))
        _pruefe(antwort, erwartet, angemeldet, "Seite")
        return

    eigenes, fremdes = testwelt.objekte[eintrag["objekt"]]

    if art == "detail":
        a_eigen = _aufruf(client, methode, reverse(eintrag["url"], kwargs={"pk": eigenes.pk}))
        a_fremd = _aufruf(client, methode, reverse(eintrag["url"], kwargs={"pk": fremdes.pk}))
        if erwartet == "eigene":
            _pruefe(a_eigen, "ja", angemeldet, "Eigener Datensatz")
            _pruefe(a_fremd, "nein", angemeldet, "Fremder Datensatz")
        else:
            _pruefe(a_eigen, erwartet, angemeldet, "Eigener Datensatz")
            _pruefe(a_fremd, erwartet, angemeldet, "Fremder Datensatz")
        return

    # Übrig bleibt die Art "liste".
    antwort = _aufruf(client, methode, reverse(eintrag["url"]))
    if erwartet in {"ja", "eigene"}:
        _pruefe(antwort, "ja", angemeldet, "Liste")
        inhalt = antwort.content.decode()
        assert escape(str(eigenes)) in inhalt, "Eigener Datensatz fehlt in der Liste."
        if erwartet == "ja":
            assert escape(str(fremdes)) in inhalt, "Fremder Datensatz fehlt in der Liste."
        else:
            assert escape(str(fremdes)) not in inhalt, "FREMDER Datensatz ist sichtbar!"
    else:
        _pruefe(antwort, erwartet, angemeldet, "Liste")
