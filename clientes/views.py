from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from cuentas.models import Usuario
from cuentas.permisos import RolRequeridoMixin

from .forms import ClienteForm, EquipoForm
from .models import Cliente, Equipo


class Registro(RolRequeridoMixin):
    """Alta y edicion: Administrador y Tecnico. El Jefe solo consulta."""

    roles_permitidos = Usuario.ROLES_REGISTRO


class ClienteListaView(LoginRequiredMixin, ListView):
    model = Cliente
    template_name = "clientes/lista.html"
    paginate_by = 20
    extra_context = {"seccion": "clientes"}

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(ci__icontains=q) | Q(telefono__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["q"] = self.request.GET.get("q", "").strip()
        return ctx


class ClienteDetalleView(LoginRequiredMixin, DetailView):
    model = Cliente
    template_name = "clientes/detalle.html"
    extra_context = {"seccion": "clientes"}


class ClienteCrearView(Registro, CreateView):
    form_class = ClienteForm
    template_name = "clientes/form.html"
    extra_context = {"titulo": "Nuevo cliente", "seccion": "clientes"}

    def form_valid(self, form):
        messages.success(self.request, "Cliente registrado.")
        return super().form_valid(form)


class ClienteEditarView(Registro, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "clientes/form.html"
    extra_context = {"titulo": "Editar cliente", "seccion": "clientes"}

    def form_valid(self, form):
        messages.success(self.request, "Cambios guardados.")
        return super().form_valid(form)


class EquipoCrearView(Registro, CreateView):
    form_class = EquipoForm
    template_name = "clientes/form.html"
    extra_context = {"titulo": "Nuevo equipo", "seccion": "clientes"}

    @cached_property
    def cliente(self):
        # Se consulta despues de verificar el permiso (no filtra si el cliente existe)
        return get_object_or_404(Cliente, pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["cliente"] = self.cliente
        return ctx

    def form_valid(self, form):
        form.instance.cliente = self.cliente
        messages.success(self.request, "Equipo registrado.")
        return super().form_valid(form)

    def get_success_url(self):
        return self.cliente.get_absolute_url()


class EquipoEditarView(Registro, UpdateView):
    model = Equipo
    form_class = EquipoForm
    template_name = "clientes/form.html"
    extra_context = {"titulo": "Editar equipo", "seccion": "clientes"}

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["cliente"] = self.object.cliente
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "Cambios guardados.")
        return super().form_valid(form)

    def get_success_url(self):
        return self.object.cliente.get_absolute_url()
