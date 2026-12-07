"""Tests für die Prüfskripte selbst: Erkennen sie wirklich, was sie erkennen sollen?

Diese Datei enthält absichtlich verbotene Muster als Testtext und ist deshalb
von scripts/verbotene_muster.py ausgenommen.
"""

from io import StringIO
from pathlib import Path

import pytest

from scripts import mutanten_pruefen, pakete_pruefen, verbotene_muster

# --- Verbotene Muster -------------------------------------------------------

SCHLECHTER_CODE = [
    ("schule/x.py", "from django.utils.safestring import mark_safe", "xss-mark-safe"),
    ("templates/x.html", "{{ name|safe }}", "xss-safe-filter"),
    ("templates/x.html", "{% autoescape off %}", "xss-autoescape"),
    ("templates/x.html", "<script>alert(1)</script>", "js-inline"),
    ("templates/x.html", '<button onclick="x()">', "js-event-attribut"),
    ("templates/x.html", '<div hx-on:click="x()">', "js-hx-on"),
    ("templates/x.html", '<a href="javascript:x()">', "js-url"),
    ("templates/x.html", '<script src="https://cdn.example.org/x.js">', "externe-ressource"),
    ("schule/x.py", "Schueler.objects.raw('SELECT 1')", "sql-roh"),
    ("schule/x.py", "connection.cursor().execute(sql)", "sql-roh"),
    ("schule/views.py", "Schueler.objects.all()", "rechte-views-direktzugriff"),
    ("schule/views.py", "get_object_or_404(Schueler, pk=pk)", "rechte-views-direktzugriff"),
    ("schule/x.py", "@csrf_exempt", "csrf-aus"),
    ("schule/forms.py", 'fields = "__all__"', "formular-alle-felder"),
    ("schule/forms.py", "    exclude = ['notiz']", "formular-alle-felder"),
    ("schule/x.py", "eval(eingabe)", "code-ausfuehrung"),
    ("schule/x.py", "import pickle", "deserialisierung"),
    ("schule/x.py", "yaml.load(daten)", "deserialisierung"),
    ("schule/x.py", "import subprocess", "shell"),
    ("schule/x.py", "import requests", "netzwerk-nach-aussen"),
    ("schule/x.py", "get(url, verify=False)", "tls-aus"),
    ("schule/x.py", "import random", "zufall-unsicher"),
    ("schule/x.py", "hashlib.md5(b'x')", "hash-schwach"),
    ("config/settings/prod.py", "DEBUG = True", "debug-an"),
    ("config/settings/prod.py", 'ALLOWED_HOSTS = ["*"]', "hosts-wildcard"),
    ("config/settings/prod.py", "SESSION_COOKIE_SECURE = False", "cookies-unsicher"),
    ("config/settings/base.py", 'SILENCED_SYSTEM_CHECKS = ["x"]', "checks-stumm"),
    ("schule/x.py", "x = 1  # noqa: E501", "pruefung-umgehen"),
    ("schule/x.py", "x = f()  # type: ignore", "pruefung-umgehen"),
    ("schule/x.py", "f()  # nosec", "pruefung-umgehen"),
    ("tests/test_x.py", "@pytest.mark.skip", "pruefung-umgehen"),
    ("tests/test_x.py", "pytest.xfail('später')", "pruefung-umgehen"),
]


@pytest.mark.parametrize(("pfad", "code", "kennung"), SCHLECHTER_CODE)
def test_verbotenes_muster_wird_erkannt(pfad: str, code: str, kennung: str) -> None:
    fehler = verbotene_muster.pruefe_text(pfad, code)
    assert any(f"[{kennung}]" in f for f in fehler), f"Nicht erkannt: {code!r} -> {fehler}"


GUTER_CODE = [
    ("schule/views.py", "schueler = get_object_or_404(sichtbare_schueler(request.user), pk=pk)"),
    ("schule/forms.py", "fields = ['vorname', 'nachname']"),
    ("schule/x.py", "muster = re.compile(r'x')"),
    ("config/settings/dev.py", "DEBUG = True"),
    ("config/settings/prod.py", 'SILENCED_SYSTEM_CHECKS = ["security.W021"]'),
    ("config/settings/test.py", 'PASSWORD_HASHERS = ["x.MD5PasswordHasher"]'),
    ("templates/x.html", '<script src="/static/x.js"></script>'),
    ("templates/x.html", '<form method="post">{% csrf_token %}</form>'),
    ("templates/x.html", "{{ name }}"),
]


@pytest.mark.parametrize(("pfad", "code"), GUTER_CODE)
def test_erlaubter_code_wird_nicht_beanstandet(pfad: str, code: str) -> None:
    assert verbotene_muster.pruefe_text(pfad, code) == []


def test_formular_ohne_csrf_token_wird_erkannt() -> None:
    fehler = verbotene_muster.pruefe_text("templates/x.html", '<form method="POST"></form>')
    assert any("[csrf-token-fehlt]" in f for f in fehler)


def test_projekt_pruefung_findet_dateien_und_verbotene_dateien(tmp_path: Path) -> None:
    (tmp_path / "schule").mkdir()
    (tmp_path / "schule" / "views.py").write_text("Schueler.objects.all()\n")
    (tmp_path / "package.json").write_text("{}")
    (tmp_path / "static").mkdir()
    (tmp_path / "static" / "fremd.js").write_text("")
    (tmp_path / "venv").mkdir()
    (tmp_path / "venv" / "egal.py").write_text("import pickle\n")
    (tmp_path / "liesmich.md").write_text("eval(")
    fehler = verbotene_muster.pruefe_projekt(tmp_path)
    assert len(fehler) == 3
    assert any("[rechte-views-direktzugriff]" in f for f in fehler)
    assert any("[verbotene-datei]" in f for f in fehler)
    assert any("[javascript]" in f for f in fehler)


def test_echtes_projekt_ist_sauber() -> None:
    assert verbotene_muster.pruefe_projekt() == []
    assert verbotene_muster.main() == 0


# --- Paketprüfung ------------------------------------------------------------


def _projekt(tmp_path: Path, eingabe: str, sperre: str | None, erlaubt: str) -> Path:
    (tmp_path / "requirements").mkdir()
    (tmp_path / "security").mkdir()
    (tmp_path / "requirements" / "prod.in").write_text(eingabe)
    if sperre is not None:
        (tmp_path / "requirements" / "prod.txt").write_text(sperre)
    (tmp_path / "security" / "erlaubte-pakete.txt").write_text(erlaubt)
    return tmp_path


GESPERRT = "django==5.2.20 \\\n    --hash=sha256:abc\n"


def test_paketpruefung_akzeptiert_freigegebene_gesperrte_pakete(tmp_path: Path) -> None:
    wurzel = _projekt(tmp_path, "-r basis.in\nDjango>=5.2  # Kommentar\n", GESPERRT, "django\n")
    assert pakete_pruefen.pruefe(wurzel) == []


def test_paketpruefung_erkennt_nicht_freigegebenes_paket(tmp_path: Path) -> None:
    wurzel = _projekt(tmp_path, "django\nerfundenes_paket[extra]>=1\n", GESPERRT, "django\n")
    fehler = pakete_pruefen.pruefe(wurzel)
    assert any("'erfundenes-paket' steht nicht" in f for f in fehler)


def test_paketpruefung_erkennt_fehlende_sperre(tmp_path: Path) -> None:
    assert any(
        "Sperrdatei" in f
        for f in pakete_pruefen.pruefe(_projekt(tmp_path, "django", None, "django"))
    )


def test_paketpruefung_erkennt_fehlende_hashes_und_version(tmp_path: Path) -> None:
    wurzel = _projekt(tmp_path, "django\ngunicorn\n", "django==5.2\n", "django\ngunicorn\n")
    fehler = pakete_pruefen.pruefe(wurzel)
    assert any("keine Prüfsummen" in f for f in fehler)
    assert any("'gunicorn' ist nicht gesperrt" in f for f in fehler)


def test_paketpruefung_ohne_eingabedateien(tmp_path: Path) -> None:
    (tmp_path / "requirements").mkdir()
    (tmp_path / "security").mkdir()
    (tmp_path / "security" / "erlaubte-pakete.txt").write_text("")
    assert pakete_pruefen.pruefe(tmp_path) == ["Keine requirements/*.in gefunden."]


def test_echte_pakete_sind_freigegeben() -> None:
    assert pakete_pruefen.pruefe() == []
    assert pakete_pruefen.main() == 0


def test_main_meldet_fehler(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pakete_pruefen, "pruefe", lambda: ["Fehler"])
    monkeypatch.setattr(verbotene_muster, "pruefe_projekt", lambda: ["Fehler"])
    assert pakete_pruefen.main() == 1
    assert verbotene_muster.main() == 1


# --- Mutationstests ------------------------------------------------------------

MUTMUT_AUSGABE = """
    schule.rechte.x_a__mutmut_1: killed
    schule.rechte.x_a__mutmut_2: survived
    schule.rechte.x_b__mutmut_3: survived
    schule.rechte.x_c__mutmut_4: no tests
"""


def test_neue_ueberlebende_mutanten_werden_gemeldet() -> None:
    bekannt = {"schule.rechte.x_a__mutmut_2"}
    assert mutanten_pruefen.neue_luecken(MUTMUT_AUSGABE, bekannt) == ["schule.rechte.x_b__mutmut_3"]


def test_mutanten_main(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    liste = tmp_path / "liste.txt"
    liste.write_text("# Kommentar\nschule.rechte.x_a__mutmut_2  # gleichwertig\n")
    monkeypatch.setattr(mutanten_pruefen, "LISTE", liste)
    monkeypatch.setattr("sys.stdin", StringIO(MUTMUT_AUSGABE))
    assert mutanten_pruefen.main() == 1
    monkeypatch.setattr("sys.stdin", StringIO("schule.rechte.x_a__mutmut_2: survived\n"))
    assert mutanten_pruefen.main() == 0


def test_echte_liste_ist_lesbar() -> None:
    assert "schule.rechte.x_hat_rolle__mutmut_5" in mutanten_pruefen.bekannte_mutanten()
