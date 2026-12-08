from decimal import Decimal
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from ordenes.models import OrdenServicio

class Diagnostico(models.Model):
    orden = models.ForeignKey(OrdenServicio, on_delete=models.PROTECT, related_name='diagnosticos')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    diagnostico = models.TextField(max_length=3000)
    pruebas = models.TextField(max_length=3000)
    acciones = models.TextField(max_length=3000)
    fecha = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ('-fecha', '-pk')

class DetalleCosto(models.Model):
    class Tipo(models.TextChoices):
        REPUESTO = 'REPUESTO', 'Repuesto'
        MANO = 'MANO', 'Mano de obra'
    orden = models.ForeignKey(OrdenServicio, on_delete=models.PROTECT, related_name='costos')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    descripcion = models.CharField(max_length=200)
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    costo_unitario = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])
    fecha = models.DateTimeField(auto_now_add=True)
    @property
    def subtotal(self):
        return self.cantidad * self.costo_unitario
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(cantidad__gte=1, costo_unitario__gte=0), name='costo_importes_validos')]

class HistorialEstado(models.Model):
    orden = models.ForeignKey(OrdenServicio, on_delete=models.PROTECT, related_name='cambios')
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    anterior = models.CharField(max_length=20, choices=OrdenServicio.Estado.choices, blank=True)
    nuevo = models.CharField(max_length=20, choices=OrdenServicio.Estado.choices)
    observacion = models.TextField(max_length=1000, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ('fecha', 'pk')
