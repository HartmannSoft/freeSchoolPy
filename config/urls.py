"""Zentrale URL-Konfiguration.

Jede neue URL braucht einen Namen und einen Eintrag in
security/rechte-matrix.toml. Sonst schlagen die Tests fehl.
"""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("verwaltung-admin/", admin.site.urls),
    path("anmelden/", auth_views.LoginView.as_view(), name="login"),
    path("abmelden/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("schule.urls")),
]
