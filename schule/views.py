"""Seiten der Schulverwaltung.

Jede View hier braucht:
1. einen Eintrag in security/rechte-matrix.toml,
2. @rolle_erforderlich(...) mit den passenden Rollen,
3. Datenzugriff nur über schule/rechte.py.
"""

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from .forms import SchuelerFormular
from .rechte import (
    ALLE_ROLLEN,
    VERWALTUNG,
    bearbeitbare_schueler,
    rolle_erforderlich,
    sichtbare_schueler,
)


@require_GET
def startseite(request: HttpRequest) -> HttpResponse:
    return render(request, "schule/startseite.html")


@require_GET
@rolle_erforderlich(*ALLE_ROLLEN)
def schueler_liste(request: HttpRequest) -> HttpResponse:
    schueler = sichtbare_schueler(request.user).select_related("lerngruppe")
    return render(request, "schule/schueler_liste.html", {"schueler_liste": schueler})


@require_GET
@rolle_erforderlich(*ALLE_ROLLEN)
def schueler_detail(request: HttpRequest, pk: int) -> HttpResponse:
    schueler = get_object_or_404(sichtbare_schueler(request.user), pk=pk)
    darf_bearbeiten = bearbeitbare_schueler(request.user).filter(pk=pk).exists()
    return render(
        request,
        "schule/schueler_detail.html",
        {"schueler": schueler, "darf_bearbeiten": darf_bearbeiten},
    )


@require_http_methods(["GET", "POST"])
@rolle_erforderlich(VERWALTUNG)
def schueler_bearbeiten(request: HttpRequest, pk: int) -> HttpResponse:
    schueler = get_object_or_404(bearbeitbare_schueler(request.user), pk=pk)
    formular = SchuelerFormular(request.POST or None, instance=schueler)
    if request.method == "POST" and formular.is_valid():
        formular.save()
        messages.success(request, "Die Änderungen wurden gespeichert.")
        return redirect("schule:schueler_detail", pk=schueler.pk)
    return render(
        request,
        "schule/schueler_formular.html",
        {"formular": formular, "schueler": schueler},
    )
