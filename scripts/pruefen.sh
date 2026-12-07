#!/usr/bin/env bash
# =============================================================================
#  ALLE PRÜFUNGEN. Muss vor jeder Übergabe vollständig bestanden sein.
#  Dieselbe Datei läuft in der CI-Pipeline (.github/workflows/pruefung.yml).
#
#  GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person.
#  Schritte dürfen nie entfernt, übersprungen oder abgeschwächt werden.
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

schritt() { printf '\n==> %s\n' "$1"; }

schritt "1/10 Paket-Erlaubnisliste und Sperrdateien"
python -m scripts.pakete_pruefen

schritt "2/10 Verbotene Muster"
python -m scripts.verbotene_muster

schritt "3/10 Formatierung und Lint (ruff)"
ruff format --check .
ruff check .

schritt "4/10 Typprüfung (mypy, strict)"
mypy .

schritt "5/10 Sicherheitsscanner (bandit)"
bandit -q -c pyproject.toml -r config konten schule scripts

schritt "6/10 Geheimnisse im Code (detect-secrets)"
git ls-files -z --cached --others --exclude-standard \
  | xargs -0 detect-secrets-hook --baseline .secrets.baseline

schritt "7/10 Migrationen vollständig"
DJANGO_SETTINGS_MODULE=config.settings.test python manage.py makemigrations --check --dry-run

schritt "8/10 Tests, Rechte-Matrix und Abdeckung (pytest)"
python -m pytest

schritt "9/10 Produktions-Einstellungen (manage.py check --deploy)"
DJANGO_SETTINGS_MODULE=config.settings.prod \
DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')" \
DJANGO_ALLOWED_HOSTS="pruefung.invalid" \
POSTGRES_DB="pruefung" \
  python manage.py check --deploy --fail-level WARNING

schritt "10/10 Bekannte Sicherheitslücken in Abhängigkeiten (pip-audit)"
pip-audit --strict --disable-pip --require-hashes \
  -r requirements/prod.txt -r requirements/dev.txt

printf '\n==> ALLE PRÜFUNGEN BESTANDEN\n'
