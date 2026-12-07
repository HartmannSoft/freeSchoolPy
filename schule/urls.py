"""URLs der Schulverwaltung. Detailseiten verwenden immer <int:pk>."""

from django.urls import path

from . import views

app_name = "schule"

urlpatterns = [
    path("", views.startseite, name="startseite"),
    path("schueler/", views.schueler_liste, name="schueler_liste"),
    path("schueler/<int:pk>/", views.schueler_detail, name="schueler_detail"),
    path("schueler/<int:pk>/bearbeiten/", views.schueler_bearbeiten, name="schueler_bearbeiten"),
]
