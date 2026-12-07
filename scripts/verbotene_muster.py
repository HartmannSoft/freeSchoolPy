"""Sucht im Projekt nach verbotenen, unsicheren Code-Mustern.

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).

Es gibt bewusst KEINEN Mechanismus, einzelne Fundstellen per Kommentar
freizugeben. Ausnahmen stehen nur hier in der Datei (Feld "ausser") und
brauchen damit immer eine Freigabe.

Aufruf:  python -m scripts.verbotene_muster
"""

import re
import sys
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

IGNORIERTE_ORDNER = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "staticfiles",
    "__pycache__",
    "mutants",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "htmlcov",
}

# Diese Dateien enthalten die Muster selbst als Text.
NICHT_PRUEFEN = {"scripts/verbotene_muster.py", "tests/test_pruefskripte.py"}

VERBOTENE_DATEIEN = {
    "package.json": "Kein npm/JavaScript-Build. Die Anwendung nutzt nur Django-Templates.",
    "package-lock.json": "Kein npm/JavaScript-Build.",
    "yarn.lock": "Kein npm/JavaScript-Build.",
    "pnpm-lock.yaml": "Kein npm/JavaScript-Build.",
    "Pipfile": "Abhängigkeiten nur über requirements/*.in (siehe AGENTS.md).",
    "poetry.lock": "Abhängigkeiten nur über requirements/*.in (siehe AGENTS.md).",
    "setup.py": "Abhängigkeiten nur über requirements/*.in (siehe AGENTS.md).",
    "requirements.txt": "Abhängigkeiten nur über requirements/*.in (siehe AGENTS.md).",
}

# JavaScript-Dateien sind nur mit Freigabe erlaubt (Liste relativer Pfade).
ERLAUBTE_JS_DATEIEN: set[str] = set()

PY = (".py",)
HTML = (".html",)


@dataclass(frozen=True)
class Regel:
    kennung: str
    muster: str
    endungen: tuple[str, ...]
    grund: str
    nur_in: tuple[str, ...] = ()
    ausser: tuple[str, ...] = ()

    def gilt_fuer(self, relativ: str) -> bool:
        if not relativ.endswith(self.endungen):
            return False
        if self.nur_in and not any(fnmatch(relativ, m) for m in self.nur_in):
            return False
        return not any(fnmatch(relativ, m) for m in self.ausser)


REGELN = [
    # --- Cross-Site-Scripting (XSS) ----------------------------------------
    Regel(
        "xss-mark-safe",
        r"\bmark_safe\b|\bSafeString\b|\bSafeText\b",
        PY,
        "Schaltet den Schutz vor Cross-Site-Scripting ab.",
    ),
    Regel(
        "xss-safe-filter",
        r"\|\s*safe(seq)?\b",
        HTML,
        "Der Filter |safe schaltet den XSS-Schutz ab.",
    ),
    Regel(
        "xss-autoescape",
        r"\{%\s*autoescape\s+off",
        HTML,
        "autoescape off schaltet den XSS-Schutz ab.",
    ),
    Regel(
        "js-inline",
        r"<script(?![^>]*\bsrc\s*=)[^>]*>",
        HTML,
        "Kein Inline-JavaScript (wird von der CSP blockiert).",
    ),
    Regel(
        "js-event-attribut",
        r"\son[a-z]+\s*=",
        HTML,
        "Keine onclick=…-Attribute (Inline-JavaScript).",
    ),
    Regel("js-hx-on", r"\bhx-on", HTML, "hx-on führt Inline-JavaScript aus."),
    Regel("js-url", r"javascript:", (*PY, *HTML), "javascript:-Links sind verboten."),
    Regel(
        "externe-ressource",
        r"""<(?:script|link|img|iframe)[^>]*(?:src|href)\s*=\s*["']?(?:https?:)?//""",
        HTML,
        "Keine Dateien von fremden Servern (CDNs). Alles lokal ausliefern.",
    ),
    # --- SQL-Injection ---------------------------------------------------------
    Regel(
        "sql-roh",
        r"\.raw\(|\.extra\(|\bRawSQL\b|\bRunSQL\b|\.cursor\(|\.execute\(|\.executemany\(",
        PY,
        "Kein eigenes SQL. Nur das Django-ORM verwenden.",
    ),
    # --- Rechte umgehen --------------------------------------------------------
    Regel(
        "rechte-views-direktzugriff",
        r"\.objects\.|get_(?:object|list)_or_404\(\s*[A-Z]\w*\s*[,)]",
        PY,
        "In Views Datensätze nur über schule/rechte.py holen.",
        nur_in=("*views.py", "*/views/*.py"),
    ),
    Regel("csrf-aus", r"\bcsrf_exempt\b", PY, "CSRF-Schutz darf nicht abgeschaltet werden."),
    Regel(
        "formular-alle-felder",
        r"""fields\s*=\s*["']__all__["']|^\s*exclude\s*=""",
        PY,
        "Formulare immer mit ausdrücklicher Feldliste (fields = [...]).",
    ),
    # --- Code-Ausführung & unsichere Daten -------------------------------------
    Regel(
        "code-ausfuehrung", r"(?<![\w.])(?:eval|exec)\s*\(|\b__import__\s*\(", PY, "Kein eval/exec."
    ),
    Regel(
        "deserialisierung",
        r"\b(?:pickle|cPickle|marshal|shelve|dill)\b|yaml\.(?:unsafe_)?load\(",
        PY,
        "Unsichere Deserialisierung kann fremden Code ausführen.",
    ),
    Regel(
        "shell",
        r"\bsubprocess\b|\bos\.(?:system|popen|exec\w*|spawn\w*)\(|shell\s*=\s*True",
        PY,
        "Keine Shell-Befehle aus der Anwendung.",
    ),
    Regel(
        "netzwerk-nach-aussen",
        r"\b(?:requests|httpx|urllib3|aiohttp|socket)\b|urllib\.request|http\.client",
        PY,
        "Die Anwendung darf keine Daten an fremde Server senden.",
    ),
    Regel(
        "tls-aus",
        r"verify\s*=\s*False|_create_unverified_context|CERT_NONE",
        PY,
        "TLS-Prüfung darf nie abgeschaltet werden.",
    ),
    Regel(
        "zufall-unsicher",
        r"^\s*(?:import random\b|from random import)",
        PY,
        "Für Sicherheitszwecke 'secrets' statt 'random' verwenden.",
    ),
    Regel(
        "hash-schwach",
        r"hashlib\.(?:md5|sha1)\(|MD5PasswordHasher|SHA1PasswordHasher",
        PY,
        "Schwache Hash-Verfahren sind verboten.",
        ausser=("config/settings/test.py",),
    ),
    # --- Einstellungen -----------------------------------------------------------
    Regel(
        "debug-an",
        r"^\s*DEBUG\s*=\s*True",
        PY,
        "DEBUG=True nur in der Entwicklung.",
        ausser=("config/settings/dev.py",),
    ),
    Regel(
        "hosts-wildcard",
        r"""ALLOWED_HOSTS\s*=.*["']\*["']""",
        PY,
        "ALLOWED_HOSTS darf kein '*' enthalten.",
    ),
    Regel(
        "cookies-unsicher",
        r"(?:SESSION|CSRF)_COOKIE_(?:SECURE|HTTPONLY)\s*=\s*False",
        PY,
        "Cookie-Schutz darf nicht abgeschaltet werden.",
    ),
    Regel(
        "checks-stumm",
        r"\bSILENCED_SYSTEM_CHECKS\b",
        PY,
        "Django-Sicherheitsprüfungen dürfen nicht stumm geschaltet werden.",
        nur_in=("config/*", "*/settings*.py"),
        ausser=("config/settings/prod.py",),
    ),
    # --- Prüfungen umgehen ----------------------------------------------------
    Regel(
        "pruefung-umgehen",
        r"#\s*(?:noqa|type:\s*ignore|nosec|pragma:\s*no\s*cover)|\bpytest\.mark\.(?:skip|skipif|xfail)\b|\bpytest\.(?:skip|xfail)\(",
        PY,
        "Prüfungen dürfen nicht abgeschaltet oder Tests übersprungen werden.",
    ),
]


def _relativ(pfad: Path, wurzel: Path) -> str:
    return pfad.relative_to(wurzel).as_posix()


def _dateien(wurzel: Path) -> list[Path]:
    return sorted(
        p
        for p in wurzel.rglob("*")
        if p.is_file() and not IGNORIERTE_ORDNER.intersection(p.relative_to(wurzel).parts)
    )


def pruefe_text(relativ: str, text: str) -> list[str]:
    """Prüft den Inhalt einer Datei und liefert Fehlermeldungen."""
    fehler: list[str] = []
    for regel in REGELN:
        if not regel.gilt_fuer(relativ):
            continue
        muster = re.compile(regel.muster, re.IGNORECASE | re.MULTILINE)
        for treffer in muster.finditer(text):
            zeile = text.count("\n", 0, treffer.start()) + 1
            fehler.append(f"{relativ}:{zeile}: [{regel.kennung}] {regel.grund}")
    if relativ.endswith(HTML):
        hat_post_formular = re.search(r"<form[^>]*method\s*=\s*[\"']?post", text, re.IGNORECASE)
        if hat_post_formular and "{% csrf_token %}" not in text:
            fehler.append(f"{relativ}: [csrf-token-fehlt] POST-Formular ohne {{% csrf_token %}}.")
    return fehler


def pruefe_projekt(wurzel: Path = WURZEL) -> list[str]:
    fehler: list[str] = []
    for pfad in _dateien(wurzel):
        relativ = _relativ(pfad, wurzel)
        if pfad.name in VERBOTENE_DATEIEN:
            fehler.append(f"{relativ}: [verbotene-datei] {VERBOTENE_DATEIEN[pfad.name]}")
            continue
        if pfad.suffix in {".js", ".mjs"} and relativ not in ERLAUBTE_JS_DATEIEN:
            fehler.append(f"{relativ}: [javascript] Neues JavaScript nur mit Freigabe.")
            continue
        if relativ in NICHT_PRUEFEN or not relativ.endswith((*PY, *HTML)):
            continue
        fehler.extend(pruefe_text(relativ, pfad.read_text(encoding="utf-8")))
    return fehler


def main() -> int:
    fehler = pruefe_projekt()
    if fehler:
        print("VERBOTENE MUSTER GEFUNDEN:\n" + "\n".join(fehler))
        return 1
    print("Keine verbotenen Muster gefunden.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
