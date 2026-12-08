from django import forms
from .models import Diagnostico, DetalleCosto
from ordenes.models import OrdenServicio

class DiagnosticoForm(forms.ModelForm):
    class Meta:
        model = Diagnostico
        fields = ('diagnostico', 'pruebas', 'acciones')
        widgets = {f: forms.Textarea(attrs={'rows':3}) for f in ('diagnostico','pruebas','acciones')}

class CostoForm(forms.ModelForm):
    class Meta:
        model = DetalleCosto
        fields = ('tipo','descripcion','cantidad','costo_unitario')

class EstadoForm(forms.Form):
    nuevo = forms.ChoiceField(label='Nuevo estado')
    observacion = forms.CharField(required=False, max_length=1000, widget=forms.Textarea(attrs={'rows':2}))
    def __init__(self, *args, orden, **kwargs):
        super().__init__(*args, **kwargs)
        from .services import TRANSICIONES
        self.fields['nuevo'].choices = [(s, OrdenServicio.Estado(s).label) for s in TRANSICIONES.get(orden.estado, ())]
    def clean(self):
        data = super().clean()
        if data.get('nuevo') == OrdenServicio.Estado.ESPERA and not data.get('observacion'):
            self.add_error('observacion', 'Indique el motivo de espera.')
        return data
