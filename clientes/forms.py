from django import forms

from .models import Cliente, Equipo


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ("nombre", "ci", "telefono", "email", "direccion")

    def clean_ci(self):
        return self.cleaned_data["ci"].strip().upper()


class EquipoForm(forms.ModelForm):
    class Meta:
        model = Equipo
        fields = ("tipo", "marca", "modelo", "numero_serie", "accesorios")

    def clean_numero_serie(self):
        return self.cleaned_data["numero_serie"].strip().upper()
