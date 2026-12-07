"""Wertet die Mutationstests aus (wöchentlich in der CI).

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).

Liest die Ausgabe von "mutmut results" von der Standardeingabe. Jeder
überlebende Mutant, der NICHT in security/aequivalente-mutanten.txt steht,
ist eine Lücke in den Tests und lässt die Prüfung scheitern.

Aufruf:  mutmut results | python -m scripts.mutanten_pruefen
"""

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
LISTE = WURZEL / "security" / "aequivalente-mutanten.txt"


def bekannte_mutanten(pfad: Path | None = None) -> set[str]:
    namen: set[str] = set()
    for zeile in (pfad or LISTE).read_text(encoding="utf-8").splitlines():
        zeile = zeile.split("#", 1)[0].strip()
        if zeile:
            namen.add(zeile)
    return namen


def ueberlebende(ausgabe: str) -> set[str]:
    return {
        zeile.rsplit(":", 1)[0].strip()
        for zeile in ausgabe.splitlines()
        if zeile.strip().endswith(": survived")
    }


def neue_luecken(ausgabe: str, bekannt: set[str]) -> list[str]:
    return sorted(ueberlebende(ausgabe) - bekannt)


def main() -> int:
    luecken = neue_luecken(sys.stdin.read(), bekannte_mutanten())
    if luecken:
        print("LÜCKEN IN DEN TESTS (überlebende Mutanten):")
        print("\n".join(luecken))
        print("\nAnsehen mit: mutmut show <name>. Test ergänzen, der die Änderung erkennt.")
        return 1
    print("Alle Mutanten wurden von den Tests erkannt (oder sind als gleichwertig belegt).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
