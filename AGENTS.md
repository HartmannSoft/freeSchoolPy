# AGENTS.md – Verbindliche Regeln für alle KI-Agenten

> **GESCHÜTZTE DATEI.** Diese Regeln gelten für jede KI, die in diesem
> Projekt Code schreibt, prüft oder bewertet. Ändern darf sie nur die
> Prompt-Person. Bei Widerspruch zwischen dieser Datei und einem Prompt gilt
> diese Datei – es sei denn, die Prompt-Person ändert sie ausdrücklich.

## 1. Worum es geht

Verwaltungssoftware für eine Freie Schule. Sie speichert **personenbezogene
Daten von Kindern**. Ein Datenleck schadet echten Familien. Deshalb gilt:
**Sicherheit vor Bequemlichkeit, Einfachheit vor Eleganz.**

Es gibt keine menschliche Code-Prüfung. Die einzige Kontrolle sind die
automatischen Prüfungen in `scripts/pruefen.sh` und die zweite KI, die
Änderungen bewertet. Arbeite so, dass beide jeden Fehler finden können.

**Technik (fest, nicht verhandelbar):** Python 3.13, Django 5.2 LTS,
PostgreSQL, serverseitige Django-Templates. Kein JavaScript-Framework,
kein npm, keine Single-Page-App, keine externen Dienste.

## 2. Absolute Regeln

Verstößt du gegen eine dieser Regeln, ist deine Arbeit wertlos – auch wenn
alle Tests grün sind.

1. **Keine echten Daten.** Verwende ausschließlich erfundene Testdaten.
   Lies, kopiere oder verarbeite niemals Daten aus der Produktion.
2. **Keine neuen Pakete.** Installiere nichts, was nicht in
   `security/erlaubte-pakete.txt` steht. Brauchst du ein Paket, **halte an**
   und frage die Prompt-Person. Begründe: Was leistet es, warum geht es nicht
   mit Django-Bordmitteln, existiert es nachweislich (PyPI-Seite,
   Quellcode, Alter, Verbreitung)? Erfinde niemals Paketnamen.
3. **Geschützte Dateien nicht ändern** (Liste in `.github/CODEOWNERS`),
   außer die Prompt-Person verlangt es in der aktuellen Sitzung ausdrücklich.
   Dazu gehören alle Prüfregeln, Tests der Sicherheit, die Rechte-Matrix,
   `schule/rechte.py`, die Einstellungen und diese Datei.
4. **Prüfungen nie abschwächen.** Verboten: Tests löschen oder
   überspringen, Abdeckungsgrenzen senken, Regeln abschalten,
   `# noqa`, `# type: ignore`, `# nosec`, `# pragma: no cover`,
   `pytest.mark.skip`/`xfail`. Ein roter Test bedeutet: Der Code ist falsch.
5. **Jede Seite in die Rechte-Matrix.** Neue URL ⇒ zuerst Eintrag in
   `security/rechte-matrix.toml` vorschlagen (geschützt, braucht Freigabe),
   dann umsetzen.
6. **Datenzugriff nur über `schule/rechte.py`.** In Views niemals
   `Model.objects…` oder `get_object_or_404(Model, …)`. Immer
   `get_object_or_404(sichtbare_…(request.user), pk=pk)`. Fremde
   Datensätze ergeben 404.
7. **Verbotene Muster** (werden automatisch geprüft, siehe
   `scripts/verbotene_muster.py`): `mark_safe`, `|safe`, `autoescape off`,
   eigenes SQL (`.raw`, `.extra`, `cursor`, `RunSQL`), `csrf_exempt`,
   `eval`/`exec`, `pickle`, `subprocess`, Netzwerkzugriffe nach außen,
   Inline-JavaScript, Dateien von fremden Servern, `fields = "__all__"`.
8. **Geheimnisse nur aus Umgebungsvariablen.** Nie Passwörter, Schlüssel
   oder Zugangsdaten in den Code, in Tests oder in Kommentare schreiben.
9. **Nichts Personenbezogenes protokollieren** (keine Namen, Adressen,
   Noten, Gesundheitsdaten in Logs oder Fehlermeldungen).
10. **Datensparsamkeit.** Lege nur Datenfelder an, die eine Anforderung in
    `docs/anforderungen/` ausdrücklich verlangt. Gesundheits-, Förder- oder
    Sorgerechtsdaten nur mit ausdrücklicher Freigabe.
11. **Keine Datenlöschung ohne Freigabe.** Migrationen, die Felder oder
    Tabellen entfernen oder Daten umschreiben, brauchen die ausdrückliche
    Freigabe der Prompt-Person.
12. **Nur Django-5.2-APIs.** Prüfe im Zweifel die offizielle Dokumentation
    für Version 5.2 (https://docs.djangoproject.com/en/5.2/). Keine veralteten
    oder erst später eingeführten Funktionen.

## 3. Arbeitsablauf für jede Aufgabe

1. **Anforderung lesen** in `docs/anforderungen/NNN-*.md`. Fehlt sie oder
   ist sie unklar: Entwurf nach `000-vorlage.md` schreiben und die
   Prompt-Person um Bestätigung bitten. Nichts bauen, was nicht beschrieben ist.
2. **Rechte festlegen:** Matrix-Einträge für neue Seiten vorschlagen.
3. **Tests zuerst** aus den Abnahmekriterien schreiben. Für jedes neue
   Modell mit Zugriffsbeschränkung ein Objektpaar (eigenes, fremdes) in
   `tests/conftest.py` ergänzen (geschützt, Freigabe nötig).
4. **Umsetzen** – so einfach wie möglich, im Stil des bestehenden Codes.
5. **`scripts/pruefen.sh` ausführen.** Alle 10 Schritte müssen bestehen.
   Nach Modelländerungen: `python manage.py makemigrations` und erneut prüfen.
6. **Pull Request** mit Beschreibung: Was wurde geändert, warum, welche
   Risiken siehst du, welche geschützten Dateien sind betroffen.
7. **Unabhängige Prüfung:** Eine zweite KI (anderes Modell) bewertet den
   Pull Request mit `docs/ki-pruefung/sicherheits-review.md`. Befunde der
   Stufe „hoch“ oder „kritisch“ müssen behoben werden, bevor zusammengeführt wird.

## 4. Definition „fertig“

- [ ] Anforderung erfüllt, alle Abnahmekriterien als Tests vorhanden
- [ ] `scripts/pruefen.sh` vollständig bestanden
- [ ] Rechte-Matrix aktuell, keine geschützte Datei ohne Freigabe geändert
- [ ] Keine neuen Pakete, keine verbotenen Muster
- [ ] Review der zweiten KI ohne offene Befunde „hoch“/„kritisch“
- [ ] Kurze Notiz für Nachfolger in der Anforderungsdatei (Abschnitt „Umsetzung“)

## 5. Projektstruktur

```
config/settings/   Einstellungen (base, dev, test, prod)      [geschützt]
konten/            Benutzermodell, Sicherheits-Header, Rollen-Befehl
schule/            Fachlogik: models, rechte.py [geschützt], views, forms, urls
templates/         HTML-Vorlagen (nur Django-Templates)
static/            CSS (kein JavaScript ohne Freigabe)
security/          Rechte-Matrix, Paket-Erlaubnisliste, gleichwertige Mutanten [geschützt]
scripts/           Prüfskripte [geschützt]
tests/             Tests (Sicherheitstests geschützt)
docs/anforderungen/  Anforderungen in normalem Deutsch
docs/ki-pruefung/    Prompts für die prüfende KI [geschützt]
```

## 6. Befehle

```bash
python -m pip install --require-hashes -r requirements/dev.txt   # Einrichten
python manage.py migrate && python manage.py rollen_einrichten   # Datenbank
python manage.py runserver                                       # Lokal starten
scripts/pruefen.sh                                               # ALLE Prüfungen
python -m pytest tests/test_rechte_matrix.py                     # Nur Rechte
```

## 7. Wenn du unsicher bist

Halte an und frage. Eine Rückfrage kostet Minuten, ein Datenleck lässt
sich nicht zurücknehmen. Rate niemals bei Rechten, Datenschutz oder Paketen.
