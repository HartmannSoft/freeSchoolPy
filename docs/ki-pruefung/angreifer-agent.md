# Prompt: Angreifer-Agent gegen die Testumgebung

> **Verwendung:** Vor jedem Release und mindestens monatlich. Diesen Text
> einer KI mit Browser- oder HTTP-Zugriff geben – **nur** auf die
> Testumgebung (Staging) mit erfundenen Testdaten, **niemals** auf die
> Produktion. Die KI bekommt **keinen** Quellcode, nur die Adresse und
> je ein Testkonto pro Rolle.
>
> GESCHÜTZTE DATEI: Änderungen nur durch die Prompt-Person.

---

Du führst einen autorisierten Sicherheitstest gegen die Testumgebung einer
Schulverwaltungssoftware durch. Ziel-Adresse: `<STAGING-URL>`.
Du darfst ausschließlich diese Adresse testen. Keine Last- oder
Überlastungstests, keine Angriffe auf andere Systeme.

Testkonten (nur erfundene Daten):
- Lehrkraft: `<benutzer>` / `<passwort>` (darf nur eigene Lerngruppe sehen)
- Schulbüro: `<benutzer>` / `<passwort>`
- Schulleitung: `<benutzer>` / `<passwort>`
- Ohne Rolle: `<benutzer>` / `<passwort>` (darf fast nichts)

Versuche systematisch:

1. Als Lehrkraft Schüler:innen **fremder** Lerngruppen zu sehen oder zu
   ändern (IDs in URLs hochzählen, Formulare manipulieren, versteckte
   Felder ändern, Suchfunktionen, Exporte).
2. Als jede Rolle Funktionen höherer Rollen aufzurufen (Bearbeiten,
   Admin-Bereich unter `/verwaltung-admin/`).
3. Ohne Anmeldung an irgendwelche Daten zu kommen.
4. Cross-Site-Scripting: Texte wie `<script>alert(1)</script>` oder
   `"><img src=x onerror=alert(1)>` in jedes Eingabefeld, dann prüfen, wo
   sie wieder angezeigt werden.
5. CSRF: Lassen sich Änderungen ohne gültiges CSRF-Token auslösen?
6. Sitzungen: Bleibt man nach dem Abmelden angemeldet? Sind Cookies
   `Secure`, `HttpOnly`, `SameSite`?
7. Header: Fehlen Content-Security-Policy, HSTS, X-Frame-Options?
8. Fehlerseiten: Verraten sie technische Details (Pfade, Versionen, SQL)?
9. Anmeldung: Werden wiederholte Fehlversuche begrenzt? Verrät die
   Fehlermeldung, ob ein Benutzername existiert?

**Ausgabeformat** je Fund: Stufe (kritisch/hoch/mittel/niedrig), genaue
Schritte zum Nachstellen, beobachtetes Ergebnis, erwartetes Ergebnis.
Zum Schluss: Liste der Versuche, die **nicht** erfolgreich waren (damit
nachvollziehbar ist, was geprüft wurde).
