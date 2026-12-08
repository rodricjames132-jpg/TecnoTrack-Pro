from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Usuario


class UsuarioCrearForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ("username", "first_name", "last_name", "email", "rol")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True


class UsuarioEditarForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ("first_name", "last_name", "email", "rol", "is_active")
        labels = {"is_active": "Cuenta habilitada"}

    def __init__(self, *args, usuario_actual=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario_actual = usuario_actual
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True

    def clean(self):
        datos = super().clean()
        # Evita que el administrador se deje sin acceso a si mismo
        if self.usuario_actual and self.instance.pk == self.usuario_actual.pk:
            if datos.get("rol") != Usuario.Rol.ADMINISTRADOR:
                self.add_error("rol", "No puede quitarse a sí mismo el rol de administrador.")
            if not datos.get("is_active"):
                self.add_error("is_active", "No puede deshabilitar su propia cuenta.")
        return datos
