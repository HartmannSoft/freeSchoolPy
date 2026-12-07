"""Prüft, dass nur freigegebene Pakete verwendet werden und alles gesperrt ist.

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).

Schützt vor erfundenen oder untergeschobenen Paketen ("Slopsquatting"):
1. Jedes Paket in requirements/*.in muss in security/erlaubte-pakete.txt stehen.
2. Jedes Paket muss in der passenden requirements/*.txt mit fester Version
   und Prüfsummen (Hashes) gesperrt sein.

Aufruf:  python -m scripts.pakete_pruefen
"""

import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


def normalisiere(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def lies_paketnamen(pfad: Path) -> set[str]:
    """Liest Paketnamen aus einer .in- oder Erlaubnisliste (ohne Versionen, Extras)."""
    namen: set[str] = set()
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        zeile = zeile.split("#", 1)[0].strip()
        if not zeile or zeile.startswith("-"):
            continue
        namen.add(normalisiere(re.split(r"[\[<>=!~;\s]", zeile, maxsplit=1)[0]))
    return namen


def gesperrte_pakete(pfad: Path) -> set[str]:
    """Pakete, die in einer .txt-Sperrdatei mit Version (==) stehen."""
    text = pfad.read_text(encoding="utf-8")
    return {normalisiere(m) for m in re.findall(r"^([A-Za-z0-9][\w.\-]*)==", text, re.MULTILINE)}


def pruefe(wurzel: Path = WURZEL) -> list[str]:
    fehler: list[str] = []
    erlaubt = lies_paketnamen(wurzel / "security" / "erlaubte-pakete.txt")
    eingaben = sorted((wurzel / "requirements").glob("*.in"))
    if not eingaben:
        fehler.append("Keine requirements/*.in gefunden.")
    for eingabe in eingaben:
        name = eingabe.relative_to(wurzel).as_posix()
        pakete = lies_paketnamen(eingabe)
        for paket in sorted(pakete - erlaubt):
            fehler.append(f"{name}: Paket '{paket}' steht nicht in security/erlaubte-pakete.txt")
        sperre = eingabe.with_suffix(".txt")
        if not sperre.exists():
            fehler.append(f"{name}: Sperrdatei {sperre.name} fehlt.")
            continue
        text = sperre.read_text(encoding="utf-8")
        if "--hash=sha256:" not in text:
            fehler.append(f"{sperre.name}: enthält keine Prüfsummen (Hashes).")
        for paket in sorted(pakete - gesperrte_pakete(sperre)):
            fehler.append(
                f"{sperre.name}: '{paket}' ist nicht gesperrt. Sperrdateien neu erzeugen."
            )
    return fehler


def main() -> int:
    fehler = pruefe()
    if fehler:
        print("PAKETPRÜFUNG FEHLGESCHLAGEN:\n" + "\n".join(fehler))
        return 1
    print("Alle Pakete sind freigegeben und gesperrt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
