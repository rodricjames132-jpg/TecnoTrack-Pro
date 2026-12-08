from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """Usuario del sistema. Deshabilitar una cuenta = is_active False."""

    class Rol(models.TextChoices):
        ADMINISTRADOR = "ADMINISTRADOR", "Administrador"
        TECNICO = "TECNICO", "Técnico"
        JEFE = "JEFE", "Jefe de Servicio Técnico"

    ROLES_REGISTRO = (Rol.ADMINISTRADOR, Rol.TECNICO)

    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.TECNICO)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.rol = self.Rol.ADMINISTRADOR
        super().save(*args, **kwargs)

    @property
    def puede_registrar(self):
        """Puede dar de alta y editar clientes y equipos (el Jefe solo consulta)."""
        return self.rol in self.ROLES_REGISTRO

    @property
    def es_administrador(self):
        return self.rol == self.Rol.ADMINISTRADOR

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_rol_display()})"
