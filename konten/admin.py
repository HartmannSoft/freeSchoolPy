"""Benutzerverwaltung im Django-Admin (nur für das Schulbüro)."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Benutzer

admin.site.register(Benutzer, UserAdmin)
