from django.contrib import messages
from django.db import transaction
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import JsonResponse
from django.views.generic import CreateView, DetailView, ListView
from django.views import View
from clientes.models import Equipo
from cuentas.models import Usuario
from cuentas.permisos import RolRequeridoMixin
from .forms import OrdenForm
from .models import OrdenServicio, ordenes_visibles


class RegistroOrden(RolRequeridoMixin):
    roles_permitidos = Usuario.ROLES_REGISTRO


class OrdenListaView(LoginRequiredMixin, ListView):
    template_name = 'ordenes/lista.html'
    paginate_by = 20
    extra_context = {'seccion': 'ordenes'}

    def get_queryset(self):
        qs = ordenes_visibles(self.request.user)
        q = self.request.GET.get('q', '').strip()
        estado = self.request.GET.get('estado', '')
        if q:
            filtro = Q(codigo__icontains=q) | Q(cliente__nombre__icontains=q) | Q(cliente__ci__icontains=q) | Q(equipo__marca__icontains=q) | Q(equipo__modelo__icontains=q) | Q(equipo__numero_serie__icontains=q)
            numero = q.upper().removeprefix('OS-')
            if numero.isascii() and numero.isdigit() and len(numero) <= 18:
                filtro |= Q(pk=int(numero))
            qs = qs.filter(filtro)
        if estado in OrdenServicio.Estado.values:
            qs = qs.filter(estado=estado)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(q=self.request.GET.get('q', ''), estado=self.request.GET.get('estado', ''), estados=OrdenServicio.Estado.choices)
        return ctx


class OrdenDetalleView(LoginRequiredMixin, DetailView):
    template_name = 'ordenes/detalle.html'
    extra_context = {'seccion': 'ordenes'}

    def get_queryset(self):
        return ordenes_visibles(self.request.user)


    def get_context_data(self, **kwargs):
        from seguimiento.services import puede_operar, total_orden
        ctx = super().get_context_data(**kwargs)
        ctx.update(puede_operar=puede_operar(self.object, self.request.user), total=total_orden(self.object))
        return ctx


class OrdenCrearView(RegistroOrden, CreateView):
    form_class = OrdenForm
    template_name = 'ordenes/form.html'
    extra_context = {'seccion': 'ordenes'}

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), 'usuario': self.request.user}

    @transaction.atomic
    def form_valid(self, form):
        from seguimiento.models import HistorialEstado
        form.instance.registrado_por = self.request.user
        response = super().form_valid(form)
        HistorialEstado.objects.create(orden=self.object, autor=self.request.user, nuevo=self.object.estado, observacion="Recepción del equipo")
        messages.success(self.request, f'Orden {self.object.numero_visible} registrada.')
        return response


class EquiposClienteView(RegistroOrden, View):
    def get(self, request, pk):
        equipos = Equipo.objects.filter(cliente_id=pk)
        return JsonResponse({'equipos': [{'id': e.pk, 'texto': str(e) + (f' · Serie {e.numero_serie}' if e.numero_serie else '')} for e in equipos]})
