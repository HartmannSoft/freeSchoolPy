"""Einstellungen für die automatischen Tests."""

import secrets

from .base import *

DEBUG = False
# Kein fester Schlüssel im Code: bei jedem Start zufällig (Tests).
SECRET_KEY = secrets.token_urlsafe(64)
ALLOWED_HOSTS = ["testserver"]

# Schnelleres Passwort-Hashing nur in Tests.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
