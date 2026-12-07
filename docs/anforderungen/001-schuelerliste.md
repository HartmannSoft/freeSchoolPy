# 001 – Schüler:innen anzeigen und bearbeiten

**Status:** Umgesetzt (Startpaket)
**Freigegeben von / am:** Prompt-Person, Projektstart

## Ziel
Lehrkräfte sehen die Schüler:innen ihrer Lerngruppen. Das Schulbüro pflegt
die Stammdaten aller Schüler:innen. Die Schulleitung hat Lesezugriff auf alle.

## Wer darf was?
| Rolle | Liste | Details | Bearbeiten |
|---|---|---|---|
| Lehrkraft | nur eigene Lerngruppen | nur eigene | nein |
| Schulbüro (verwaltung) | alle | alle | ja (auch im Admin) |
| Schulleitung | alle | alle | nein |
| Ohne Rolle | nein | nein | nein |
| Nicht angemeldet | → Anmeldung | → Anmeldung | → Anmeldung |

## Daten
- Vorname, Nachname: zur Identifikation nötig.
- Lerngruppe: bestimmt, welche Lehrkraft Zugriff hat.

## Abnahmekriterien
1. Eine Lehrkraft sieht in der Liste nur Schüler:innen ihrer Lerngruppen.
2. Ruft eine Lehrkraft die Detailseite einer fremden Schülerin auf, erhält
   sie „nicht gefunden“ (404).
3. Nur das Schulbüro kann Daten ändern; alle anderen erhalten 403, und die
   Daten bleiben unverändert.
4. Ein Konto ohne Rolle sieht nichts, auch wenn es versehentlich als
   Lehrkraft einer Lerngruppe eingetragen ist.

## Umsetzung
`schule/models.py`, `schule/rechte.py`, `schule/views.py`, Matrix-Einträge
`schule:*`. Tests: `tests/test_rechte_matrix.py`, `tests/test_schule.py`.
