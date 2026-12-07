"""Formulare. Immer mit ausdrücklicher Feldliste, nie automatisch alle Felder."""

from django import forms

from .models import Lerngruppe, Schueler


class SchuelerFormular(forms.ModelForm[Schueler]):
    lerngruppe = forms.ModelChoiceField(queryset=Lerngruppe.objects.all(), label="Lerngruppe")

    class Meta:
        model = Schueler
        fields = ("vorname", "nachname", "lerngruppe")
