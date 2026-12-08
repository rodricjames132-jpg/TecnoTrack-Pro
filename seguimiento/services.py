from django.core.exceptions import ValidationError, PermissionDenied
from ordenes.models import OrdenServicio
from cuentas.models import Usuario
from .models import HistorialEstado
from decimal import Decimal

E = OrdenServicio.Estado
TRANSICIONES = {E.RECIBIDO:(E.DIAGNOSTICO,), E.DIAGNOSTICO:(E.REPARACION,E.ESPERA), E.REPARACION:(E.ESPERA,E.FINALIZADO), E.ESPERA:(E.DIAGNOSTICO,E.REPARACION), E.FINALIZADO:(E.ENTREGADO,), E.ENTREGADO:()}
def puede_operar(orden, usuario):
    return usuario.rol == Usuario.Rol.TECNICO and orden.tecnico_id == usuario.pk

def total_orden(orden):
    return sum((c.subtotal for c in orden.costos.all()), Decimal('0.00'))

def cambiar_estado(orden, usuario, nuevo, observacion):
    if not puede_operar(orden, usuario):
        raise PermissionDenied
    if nuevo not in TRANSICIONES.get(orden.estado, ()):
        raise ValidationError('Transición no permitida.')
    if nuevo == E.FINALIZADO and not orden.diagnosticos.exists():
        raise ValidationError('Registre un diagnóstico antes de finalizar.')
    if nuevo == E.ESPERA and not observacion.strip():
        raise ValidationError('Indique el motivo de espera.')
    anterior = orden.estado
    orden.estado = nuevo
    orden.save(update_fields=['estado'])
    HistorialEstado.objects.create(orden=orden, autor=usuario, anterior=anterior, nuevo=nuevo, observacion=observacion)
