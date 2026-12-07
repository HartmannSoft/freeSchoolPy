# 002 – Zwei-Faktor-Anmeldung für alle Konten (Pflicht)

**Status:** Entwurf – nächste Aufgabe
**Freigegeben von / am:** (offen)

## Ziel
Ein gestohlenes Passwort allein reicht nicht, um an Schülerdaten zu kommen.
Jedes Konto muss bei der Anmeldung einen zweiten Faktor nachweisen.

## Wer darf was?
Alle Rollen: Nach der Passwort-Eingabe ist ein zweiter Faktor Pflicht.
Ohne eingerichteten zweiten Faktor ist nach der Anmeldung **nur** die Seite
zur Einrichtung erreichbar.

## Daten
- Geheimnis für die Authenticator-App (TOTP), verschlüsselt gespeichert.
- Wiederherstellungscodes (nur als Hash gespeichert).
- Optional: Passkeys (WebAuthn).

## Abnahmekriterien
1. Ein Konto ohne zweiten Faktor wird nach der Anmeldung zwingend zur
   Einrichtung geleitet und kann keine andere Seite aufrufen.
2. Mit richtigem Passwort, aber falschem Code: kein Zugriff.
3. Wiederholte falsche Codes werden begrenzt (Rate-Limit).
4. Wiederherstellungscodes funktionieren genau einmal.
5. Die Rechte-Matrix-Tests laufen weiterhin vollständig (Testkonten mit
   eingerichtetem zweiten Faktor).

## Hinweis für die KI
Dafür wird voraussichtlich ein zusätzliches Paket nötig
(z. B. `django-allauth` mit MFA-Modul). **Nicht selbst installieren.**
Erst Vorschlag mit Begründung an die Prompt-Person (AGENTS.md, Regel 2).
Änderungen an Einstellungen, Matrix und Erlaubnisliste brauchen Freigabe.

## Nicht Teil dieser Anforderung
SMS als zweiter Faktor (unsicher), Anmeldung über fremde Konten (Google usw.).
