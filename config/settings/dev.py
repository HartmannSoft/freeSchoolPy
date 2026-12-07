"""Einstellungen für die lokale Entwicklung. Niemals in Produktion verwenden.

Hier gibt es nur erfundene Testdaten. Echte Schülerdaten sind in der
Entwicklung verboten (siehe AGENTS.md).
"""

import secrets

from .base import *

DEBUG = True
# Kein fester Schlüssel im Code: bei jedem Start zufällig.
# (Anmeldungen gelten deshalb nur bis zum Neustart des Entwicklungsservers.)
SECRET_KEY = secrets.token_urlsafe(64)
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
