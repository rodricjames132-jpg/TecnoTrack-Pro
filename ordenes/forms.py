from django import forms
from clientes.models import Equipo
from cuentas.models import Usuario
from .models import OrdenServicio


class OrdenForm(forms.ModelForm):
    class Meta:
        model = OrdenServicio
        fields = ('cliente', 'equipo', 'tecnico', 'fecha_recepcion', 'falla', 'observaciones')
        widgets = {'fecha_recepcion': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}), 'falla': forms.Textarea(attrs={'rows': 4}), 'observaciones': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha_recepcion'].input_formats = ['%Y-%m-%d']
        self.fields['tecnico'].queryset = Usuario.objects.filter(rol=Usuario.Rol.TECNICO, is_active=True).order_by('username')
        if usuario.rol == Usuario.Rol.TECNICO:
            self.fields['tecnico'].queryset = self.fields['tecnico'].queryset.filter(pk=usuario.pk)
            self.fields['tecnico'].initial = usuario.pk
        self.fields['equipo'].queryset = Equipo.objects.none()
        cliente = self.data.get('cliente') if self.is_bound else self.initial.get('cliente')
        try:
            self.fields['equipo'].queryset = Equipo.objects.filter(cliente_id=int(cliente))
        except (ValueError, TypeError, OverflowError):
            pass
