"""Legt die Rollen (Gruppen) und ihre Admin-Rechte an. Darf beliebig oft laufen.

Aufruf nach jedem Deployment:  python manage.py rollen_einrichten

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).
"""

from typing import Any

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from schule.rechte import ALLE_ROLLEN, VERWALTUNG

# Nur das Schulbüro arbeitet im Django-Admin. Diese Rechte gelten dort.
ADMIN_RECHTE = {
    VERWALTUNG: [
        "schule.view_lerngruppe",
        "schule.add_lerngruppe",
        "schule.change_lerngruppe",
        "schule.view_schueler",
        "schule.add_schueler",
        "schule.change_schueler",
    ],
}


class Command(BaseCommand):
    help = "Legt die Rollen an und setzt ihre Admin-Rechte (idempotent)."

    def handle(self, *_args: Any, **_options: Any) -> None:
        for rolle in ALLE_ROLLEN:
            gruppe, _ = Group.objects.get_or_create(name=rolle)
            rechte = []
            for kennung in ADMIN_RECHTE.get(rolle, []):
                app_label, codename = kennung.split(".")
                rechte.append(
                    Permission.objects.get(content_type__app_label=app_label, codename=codename)
                )
            gruppe.permissions.set(rechte)
        self.stdout.write(self.style.SUCCESS(f"Rollen eingerichtet: {', '.join(ALLE_ROLLEN)}"))
