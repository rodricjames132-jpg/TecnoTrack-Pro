import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from clientes.models import Cliente, Equipo
from cuentas.models import Usuario


def codigo_orden():
    return 'OS-' + uuid.uuid4().hex.upper()


class OrdenServicio(models.Model):
    class Estado(models.TextChoices):
        RECIBIDO = 'RECIBIDO', 'Recibido'
        DIAGNOSTICO = 'DIAGNOSTICO', 'En diagnóstico'
        REPARACION = 'REPARACION', 'En reparación'
        ESPERA = 'ESPERA', 'En espera'
        FINALIZADO = 'FINALIZADO', 'Finalizado'
        ENTREGADO = 'ENTREGADO', 'Entregado'

    codigo = models.CharField(max_length=35, unique=True, default=codigo_orden, editable=False)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name='ordenes')
    equipo = models.ForeignKey(Equipo, on_delete=models.PROTECT, related_name='ordenes')
    tecnico = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='ordenes_asignadas', limit_choices_to={'rol': Usuario.Rol.TECNICO, 'is_active': True}, verbose_name='Técnico responsable')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='ordenes_registradas')
    falla = models.TextField('Falla reportada', max_length=2000)
    observaciones = models.TextField(max_length=2000, blank=True)
    fecha_recepcion = models.DateField('Fecha de recepción', default=timezone.localdate)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.RECIBIDO, editable=False, db_index=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-creado', '-pk')

    def clean(self):
        super().clean()
        errores = {}
        if self.equipo_id and self.cliente_id and self.equipo.cliente_id != self.cliente_id:
            errores['equipo'] = 'El equipo no pertenece al cliente seleccionado.'
        if self.tecnico_id and (self.tecnico.rol != Usuario.Rol.TECNICO or not self.tecnico.is_active):
            errores['tecnico'] = 'Seleccione un técnico activo.'
        if self.fecha_recepcion and self.fecha_recepcion > timezone.localdate():
            errores['fecha_recepcion'] = 'La fecha no puede ser futura.'
        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return self.codigo

    def get_absolute_url(self):
        return reverse('orden_detalle', args=[self.pk])

    @property
    def numero_visible(self):
        return f'OS-{self.pk:06d}' if self.pk else self.codigo


def ordenes_visibles(usuario):
    qs = OrdenServicio.objects.select_related('cliente', 'equipo', 'tecnico', 'registrado_por')
    if usuario.rol == Usuario.Rol.TECNICO:
        return qs.filter(tecnico=usuario)
    if usuario.rol in (Usuario.Rol.ADMINISTRADOR, Usuario.Rol.JEFE):
        return qs
    return qs.none()
