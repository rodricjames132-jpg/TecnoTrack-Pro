from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Count
from django.utils.dateparse import parse_date
from django.utils import timezone
from decimal import Decimal
from cuentas.models import Usuario
from ordenes.models import OrdenServicio, ordenes_visibles
from clientes.models import Equipo
from .forms import DiagnosticoForm, CostoForm, EstadoForm
from .services import puede_operar, cambiar_estado, total_orden

@login_required
@require_http_methods(['GET','POST'])
def operacion(request, pk, tipo):
    if tipo not in ('diagnostico','costo','estado'):
        from django.http import Http404
        raise Http404
    with transaction.atomic():
        orden = get_object_or_404(ordenes_visibles(request.user).select_for_update(of=('self',)), pk=pk)
        if not puede_operar(orden, request.user) or orden.estado == OrdenServicio.Estado.ENTREGADO or (orden.estado == OrdenServicio.Estado.FINALIZADO and tipo != 'estado'):
            raise PermissionDenied
        data = request.POST if request.method == 'POST' else None
        form = EstadoForm(data, orden=orden) if tipo == 'estado' else (DiagnosticoForm(data) if tipo == 'diagnostico' else CostoForm(data))
        if request.method == 'POST' and form.is_valid():
            try:
                if tipo == 'estado':
                    cambiar_estado(orden, request.user, **form.cleaned_data)
                else:
                    obj = form.save(commit=False)
                    obj.orden, obj.autor = orden, request.user
                    obj.save()
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(request, 'Información registrada correctamente.')
                return redirect(orden.get_absolute_url())
    return render(request, 'seguimiento/form.html', {'orden':orden,'form':form,'titulo':{'diagnostico':'Registrar diagnóstico y acciones','costo':'Registrar repuesto o mano de obra','estado':'Actualizar estado'}[tipo], 'seccion':'ordenes'})

@login_required
def historial(request):
    q = request.GET.get('q','').strip()
    qs = ordenes_visibles(request.user)
    equipos = Equipo.objects.filter(pk__in=qs.values('equipo_id'))
    if request.user.rol != Usuario.Rol.TECNICO:
        equipos = Equipo.objects.all()
    if q:
        filtro = Q(marca__icontains=q)|Q(modelo__icontains=q)|Q(numero_serie__icontains=q)|Q(cliente__nombre__icontains=q)
        if q.isascii() and q.isdigit() and len(q)<18:
            filtro |= Q(pk=int(q))
        equipos = equipos.filter(filtro)
    equipo = None
    ordenes = []
    pk = request.GET.get('equipo','')
    if pk.isascii() and pk.isdigit() and len(pk)<18:
        equipo = get_object_or_404(Equipo.objects.filter(pk__in=qs.values('equipo_id')) if request.user.rol == Usuario.Rol.TECNICO else Equipo.objects.all(), pk=pk)
        ordenes = list(qs.filter(equipo=equipo).prefetch_related('costos','diagnosticos'))
        for o in ordenes: o.total = total_orden(o)
    return render(request,'seguimiento/historial.html',{'equipos':equipos.select_related('cliente')[:100], 'equipo':equipo,'ordenes':ordenes,'q':q,'seccion':'historial'})

@login_required
def reportes(request):
    if request.user.rol not in (Usuario.Rol.ADMINISTRADOR, Usuario.Rol.JEFE):
        raise PermissionDenied
    qs = ordenes_visibles(request.user)
    estado = request.GET.get('estado','')
    desde, hasta = request.GET.get('desde',''), request.GET.get('hasta','')
    error = ''
    try:
        d = parse_date(desde) if desde else None
        h = parse_date(hasta) if hasta else None
        if (desde and not d) or (hasta and not h) or (d and h and d>h): raise ValueError
    except ValueError:
        error = 'Revise el intervalo de fechas.'
        qs = qs.none()
    else:
        if d: qs = qs.filter(fecha_recepcion__gte=d)
        if h: qs = qs.filter(fecha_recepcion__lte=h)
    if estado in OrdenServicio.Estado.values: qs = qs.filter(estado=estado)
    conteos = dict(qs.order_by().values_list('estado').annotate(n=Count('pk')))
    ordenes = list(qs.prefetch_related('costos','cambios'))
    for o in ordenes:
        o.total = total_orden(o)
        entrega = next((c for c in o.cambios.all() if c.nuevo == OrdenServicio.Estado.ENTREGADO), None)
        o.dias = (timezone.localdate(entrega.fecha)-o.fecha_recepcion).days if entrega else None
    return render(request,'seguimiento/reportes.html',{'ordenes':ordenes,'total':sum((o.total for o in ordenes),Decimal('0.00')),'conteos':[(label,conteos.get(s,0)) for s,label in OrdenServicio.Estado.choices],'estados':OrdenServicio.Estado.choices,'estado':estado,'desde':desde,'hasta':hasta,'error':error,'seccion':'reportes'})
