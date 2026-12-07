"""Zusätzliche Sicherheits-Header für jede Antwort.

GESCHÜTZTE DATEI: Änderungen nur mit Freigabe der Prompt-Person (siehe AGENTS.md).
"""

from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse


class SicherheitsHeaderMiddleware:
    """Setzt Content-Security-Policy, Permissions-Policy und Cache-Verbot."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        response["Content-Security-Policy"] = settings.CONTENT_SECURITY_POLICY
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
        # Seiten mit personenbezogenen Daten dürfen weder im Browser noch in
        # Zwischenspeichern (Proxys) gespeichert werden.
        if request.user.is_authenticated:
            response["Cache-Control"] = "no-store"
        return response
