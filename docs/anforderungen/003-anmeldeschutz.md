# 003 – Schutz der Anmeldung vor Passwort-Raten

**Status:** Entwurf
**Freigegeben von / am:** (offen)

## Ziel
Automatisiertes Durchprobieren von Passwörtern wird verhindert.

## Abnahmekriterien
1. Nach 5 fehlgeschlagenen Anmeldungen für denselben Benutzernamen innerhalb
   von 15 Minuten wird jede weitere Anmeldung für diesen Namen 15 Minuten
   lang abgelehnt – auch mit richtigem Passwort.
2. Dasselbe gilt pro IP-Adresse nach 20 Fehlversuchen.
3. Die Fehlermeldung verrät nicht, ob ein Benutzername existiert.
4. Gesperrte Versuche werden ohne Passwort und ohne Klarnamen protokolliert.

## Hinweis für die KI
Möglichst ohne neues Paket mit Djangos Bordmitteln (Cache-Framework,
Signal `user_login_failed`) umsetzen. Falls doch ein Paket nötig scheint:
erst Vorschlag an die Prompt-Person.
