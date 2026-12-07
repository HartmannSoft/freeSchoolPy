# Sicherheitskonzept (Kurzfassung)

Grundgedanke: Ein einzelner Fehler der KI darf keinen großen Schaden
anrichten. Deshalb mehrere voneinander unabhängige Schutzschichten.

## Schicht 1 – Betrieb (wirkt auch bei Fehlern im Code)

| Maßnahme | Stand |
|---|---|
| Anwendung **nicht öffentlich** erreichbar, nur über VPN (z. B. WireGuard) | offen – Serverpaket folgt |
| Reverse-Proxy mit TLS (z. B. Caddy), setzt `X-Forwarded-Proto` | offen |
| PostgreSQL nur lokal erreichbar, eigener Nutzer mit minimalen Rechten | offen |
| Verschlüsselte Backups, eine Kopie offline, monatliche Wiederherstellungsprobe | offen |
| Automatische Sicherheitsupdates des Betriebssystems | offen |
| Getrennte Testumgebung (Staging) nur mit erfundenen Daten | offen |

## Schicht 2 – Anwendung (im Startpaket umgesetzt)

- Anmeldung ist für **jede** Seite Pflicht (`LoginRequiredMiddleware`);
  Ausnahmen nur über die Rechte-Matrix.
- Rollen und Datensichtbarkeit zentral in `schule/rechte.py`;
  fremde Datensätze ergeben 404.
- Content-Security-Policy ohne Inline-JavaScript und ohne fremde Server,
  `X-Frame-Options: DENY`, `nosniff`, `no-store` für angemeldete Seiten.
- Produktion: HTTPS-Zwang, HSTS, sichere Cookies; startet nicht bei
  fehlenden oder unsicheren Einstellungen.
- Passwörter mindestens 12 Zeichen, Sitzungen enden nach 8 Stunden und
  beim Schließen des Browsers.
- Offen: Pflicht-2FA (Anforderung 002), Anmeldeschutz (Anforderung 003).

## Schicht 3 – Automatische Prüfungen (bei jeder Änderung)

`scripts/pruefen.sh` – 10 Schritte, siehe README. Dazu in der CI:
Semgrep bei jedem Pull Request; wöchentlich neue Lücken in Paketen,
Mutationstests und (sobald Staging existiert) ein OWASP-ZAP-Angriffstest.

## Schicht 4 – KI prüft KI

- Zweites Modell (anderer Anbieter) bewertet jeden Pull Request:
  `docs/ki-pruefung/sicherheits-review.md`.
- Angreifer-Agent ohne Quellcode-Zugang testet die Testumgebung:
  `docs/ki-pruefung/angreifer-agent.md`.

## Grenzen (ehrlich)

Kein Aufbau garantiert absolute Sicherheit. Restrisiko sind Fehler, die
weder eine der KIs noch ein automatisches Werkzeug erkennt. Schicht 1 – vor
allem die fehlende Erreichbarkeit aus dem Internet – begrenzt deren Folgen.
Die datenschutzrechtliche Verantwortung (DSGVO) bleibt beim Schulträger.
