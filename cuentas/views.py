from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from .forms import UsuarioCrearForm, UsuarioEditarForm
from .models import Usuario
from .permisos import RolRequeridoMixin


class IngresarView(LoginView):
    template_name = "login.html"
    redirect_authenticated_user = True


class PanelView(LoginRequiredMixin, TemplateView):
    template_name = "panel.html"
    extra_context = {"seccion": "panel"}

    def get_context_data(self, **kwargs):
        from django.db.models import Count
        from ordenes.models import OrdenServicio, ordenes_visibles
        ctx = super().get_context_data(**kwargs)
        qs = ordenes_visibles(self.request.user)
        conteos = dict(qs.order_by().values_list('estado').annotate(total=Count('pk')))
        ctx['metricas'] = [('Total', sum(conteos.values()))] + [(nombre, conteos.get(valor, 0)) for valor, nombre in OrdenServicio.Estado.choices]
        ctx['recientes'] = qs[:5]
        return ctx


class SoloAdministrador(RolRequeridoMixin):
    roles_permitidos = (Usuario.Rol.ADMINISTRADOR,)


class UsuarioListaView(SoloAdministrador, ListView):
    model = Usuario
    template_name = "usuarios/lista.html"
    ordering = ("username",)
    extra_context = {"seccion": "usuarios"}


class UsuarioCrearView(SoloAdministrador, CreateView):
    form_class = UsuarioCrearForm
    template_name = "usuarios/form.html"
    success_url = reverse_lazy("usuario_lista")
    extra_context = {"titulo": "Nuevo usuario", "seccion": "usuarios"}

    def form_valid(self, form):
        messages.success(self.request, "Usuario creado correctamente.")
        return super().form_valid(form)


class UsuarioEditarView(SoloAdministrador, UpdateView):
    model = Usuario
    form_class = UsuarioEditarForm
    template_name = "usuarios/form.html"
    success_url = reverse_lazy("usuario_lista")
    extra_context = {"titulo": "Editar usuario", "seccion": "usuarios"}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["usuario_actual"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Cambios guardados.")
        return super().form_valid(form)
