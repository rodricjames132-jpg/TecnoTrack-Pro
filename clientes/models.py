from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse


class Cliente(models.Model):
    nombre = models.CharField("Nombre completo", max_length=120)
    ci = models.CharField(
        "CI o NIT", max_length=15, unique=True,
        validators=[RegexValidator(r"^[0-9A-Za-z\-]{5,15}$", "Use de 5 a 15 letras, números o guiones.")],
    )
    telefono = models.CharField(
        "Teléfono", max_length=20,
        validators=[RegexValidator(r"^[0-9+\s\-]{7,20}$", "Ingrese un teléfono válido (solo números, +, espacios o guiones).")],
    )
    email = models.EmailField("Correo electrónico", blank=True)
    direccion = models.CharField("Dirección", max_length=200, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("nombre",)

    def __str__(self):
        return f"{self.nombre} ({self.ci})"

    def get_absolute_url(self):
        return reverse("cliente_detalle", args=[self.pk])


class Equipo(models.Model):
    class Tipo(models.TextChoices):
        LAPTOP = "LAPTOP", "Laptop"
        ESCRITORIO = "ESCRITORIO", "PC de escritorio"
        TODO_EN_UNO = "TODO_EN_UNO", "Todo en uno"
        OTRO = "OTRO", "Otro"

    # PROTECT: un cliente con equipos no se elimina, para conservar el historial (RN-03/04)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="equipos")
    tipo = models.CharField("Tipo de equipo", max_length=15, choices=Tipo.choices, default=Tipo.LAPTOP)
    marca = models.CharField(max_length=60)
    modelo = models.CharField(max_length=60)
    numero_serie = models.CharField("N.º de serie", max_length=60, blank=True)
    accesorios = models.CharField("Accesorios recibidos", max_length=200, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("marca", "modelo")
        constraints = [
            models.UniqueConstraint(
                fields=["numero_serie"], condition=~Q(numero_serie=""),
                name="equipo_numero_serie_unico", violation_error_message="Ya existe un equipo con ese número de serie.",
            )
        ]

    def __str__(self):
        return f"{self.get_tipo_display()} {self.marca} {self.modelo}"
