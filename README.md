# Schulverwaltung – Startpaket

Grundgerüst für eine Schulverwaltung, die **vollständig von KI entwickelt,
getestet und bewertet** wird. Eine Person (die *Prompt-Person*) gibt die
Aufgaben vor und gibt Änderungen frei. Alles andere übernehmen KI-Agenten –
kontrolliert durch automatische Prüfungen, die sie nicht umgehen können.

**Technik:** Python 3.13 · Django 5.2 LTS · PostgreSQL · Django-Templates

## Was drin ist

| Bereich | Datei(en) |
|---|---|
| Regeln für alle KI-Agenten | `AGENTS.md` (+ `CLAUDE.md` verweist darauf) |
| Rechte-Matrix: Wer darf was? | `security/rechte-matrix.toml` |
| Automatisch erzeugte Rechte-Tests | `tests/test_rechte_matrix.py` |
| Alle Prüfungen in einem Befehl | `scripts/pruefen.sh` |
| CI-Pipeline (GitHub Actions) | `.github/workflows/` |
| Erlaubte Pakete | `security/erlaubte-pakete.txt` |
| Prompts für die prüfende KI | `docs/ki-pruefung/` |
| Anforderungen (Vorlage + Beispiele) | `docs/anforderungen/` |
| Sicherheitskonzept | `docs/sicherheitskonzept.md` |
| Beispiel-Funktion | Schülerliste mit Rollen (Lehrkraft, Schulbüro, Schulleitung) |

## Die Prüfungen (`scripts/pruefen.sh`)

| # | Prüfung | Was sie verhindert |
|---|---|---|
| 1 | Paket-Erlaubnisliste + Sperrdateien mit Prüfsummen | erfundene oder untergeschobene Pakete |
| 2 | Verbotene Muster | XSS, SQL-Injection, Rechte-Umgehung, abgeschaltete Prüfungen u. v. m. |
| 3 | ruff (Format + Lint) | Fehlerquellen, uneinheitlicher Code |
| 4 | mypy (strict) | Typfehler |
| 5 | bandit | bekannte unsichere Python-Muster |
| 6 | detect-secrets | Passwörter/Schlüssel im Code |
| 7 | Migrationen vollständig | vergessene Datenbankänderungen |
| 8 | pytest + Rechte-Matrix + ≥ 95 % Abdeckung | falsches Verhalten, falsche Rechte |
| 9 | `check --deploy` mit Produktions-Einstellungen | unsichere Produktionskonfiguration |
| 10 | pip-audit | bekannte Lücken in Paketen |

Zusätzlich in der CI: **Semgrep** bei jedem Pull Request; **wöchentlich**
pip-audit, **Mutationstests** (prüfen, ob die Tests Fehler überhaupt
bemerken) und – sobald eine Testumgebung existiert – **OWASP ZAP**.

## Einrichtung (einmalig, ca. 30 Minuten)

1. **Privates** GitHub-Repository anlegen und diesen Ordner hochladen.
2. In `.github/CODEOWNERS` `@PROMPT-PERSON` durch deinen GitHub-Namen ersetzen.
3. Der KI ein **eigenes GitHub-Konto** (oder eine GitHub-App) geben – nicht
   dein Konto. Nur so greift die Freigabepflicht.
4. In GitHub unter *Settings → Branches → Branch protection rule* für `main`:
   - *Require a pull request before merging* → *Require approvals: 1*
   - *Require review from Code Owners*
   - *Require status checks to pass*: `Alle Pruefungen (scripts/pruefen.sh)`
     und `Sicherheitsscanner Semgrep`
   - *Do not allow bypassing the above settings*
5. *Settings → Code security*: Dependabot alerts und security updates einschalten.
6. Lokal (optional) testen:
   ```bash
   python3.13 -m venv .venv && source .venv/bin/activate
   python -m pip install --require-hashes -r requirements/dev.txt
   python manage.py migrate && python manage.py rollen_einrichten
   scripts/pruefen.sh
   ```

## Dein Arbeitsablauf als Prompt-Person

1. **Anforderung schreiben** in `docs/anforderungen/` (Vorlage `000-vorlage.md`)
   – in normalem Deutsch: Ziel, wer darf was, welche Daten, Abnahmekriterien.
2. **KI beauftragen:** „Setze docs/anforderungen/00X um. Halte dich an AGENTS.md.“
3. KI öffnet einen **Pull Request**. Die Pipeline prüft automatisch.
4. **Zweite KI prüfen lassen** mit `docs/ki-pruefung/sicherheits-review.md`.
5. **Freigeben**, wenn: Pipeline grün, Review ohne „hoch“/„kritisch“.
   Achte besonders auf geändertes in `security/rechte-matrix.toml` – das ist
   die eine Datei, die du selbst lesen solltest: Sie sagt in einfacher
   Tabellenform, wer was darf.

## Was noch fehlt (nächste Schritte)

- Anforderung 002: Pflicht-Zwei-Faktor-Anmeldung
- Anforderung 003: Schutz vor Passwort-Raten
- Serverpaket: VPN, Reverse-Proxy, Backups, Testumgebung (siehe
  `docs/sicherheitskonzept.md`, Schicht 1)

Die Anwendung **erst mit echten Daten betreiben, wenn 002, 003 und das
Serverpaket umgesetzt sind.**
# freeSchoolPy
