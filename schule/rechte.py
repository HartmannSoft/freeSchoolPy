"""Zentrale Rechteprüfung. ALLE Zugriffsentscheidungen laufen über diese Datei.

Regeln:
- Views holen Datensätze ausschließlich über die sichtbare_*()-Funktionen.
  Direkter Zugriff über Model.objects ist in views.py verboten (wird
  automatisch geprüft).
- Ein fremder Datensatz führt zu 404 (nicht 403), damit nicht einmal
  erkennbar ist, ob er existiert.
- Grundsatz: Was hier nicht ausdrücklich erlaubt ist, ist verboten.
"""

from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponseBase

from konten.models import Benutzer

from .models import Schueler

VERWALTUNG = "verwaltung"
LEHRKRAFT = "lehrkraft"
SCHULLEITUNG = "schulleitung"
ALLE_ROLLEN = (VERWALTUNG, LEHRKRAFT, SCHULLEITUNG)

P = ParamSpec("P")
R = TypeVar("R", bound=HttpResponseBase)


def hat_rolle(benutzer: object, *rollen: str) -> bool:
    """True, wenn der Benutzer angemeldet ist und mindestens eine der Rollen hat."""
    if not getattr(benutzer, "is_authenticated", False) or not getattr(
        benutzer, "is_active", False
    ):
        return False
    gruppen = getattr(benutzer, "groups", None)
    if gruppen is None:
        return False
    return bool(gruppen.filter(name__in=rollen).exists())


def rolle_erforderlich(
    *rollen: str,
) -> Callable[[Callable[..., R]], Callable[..., R]]:
    """Decorator für Views: ohne passende Rolle gibt es 403."""
    unbekannt = set(rollen) - set(ALLE_ROLLEN)
    if not rollen or unbekannt:
        raise ValueError(f"Ungültige Rollen: {sorted(unbekannt) or 'keine angegeben'}")

    def decorator(view: Callable[..., R]) -> Callable[..., R]:
        @wraps(view)
        def geschuetzt(request: HttpRequest, *args: object, **kwargs: object) -> R:
            if not hat_rolle(request.user, *rollen):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return geschuetzt

    return decorator


def sichtbare_schueler(benutzer: object) -> QuerySet[Schueler]:
    """Alle Schüler:innen, die dieser Benutzer sehen darf."""
    if hat_rolle(benutzer, VERWALTUNG, SCHULLEITUNG):
        return Schueler.objects.all()
    if isinstance(benutzer, Benutzer) and hat_rolle(benutzer, LEHRKRAFT):
        return Schueler.objects.filter(lerngruppe__lehrkraefte=benutzer).distinct()
    return Schueler.objects.none()


def bearbeitbare_schueler(benutzer: object) -> QuerySet[Schueler]:
    """Alle Schüler:innen, deren Daten dieser Benutzer ändern darf."""
    if hat_rolle(benutzer, VERWALTUNG):
        return Schueler.objects.all()
    return Schueler.objects.none()
