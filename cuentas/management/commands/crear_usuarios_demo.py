from django.core.management.base import BaseCommand

from cuentas.models import Usuario

DEMO = (
    ("admin1", "Ana", "Administradora", Usuario.Rol.ADMINISTRADOR),
    ("tecnico1", "Luis", "Técnico", Usuario.Rol.TECNICO),
    ("jefe1", "Marta", "Jefa de Servicio", Usuario.Rol.JEFE),
)


class Command(BaseCommand):
    help = "Crea un usuario de ejemplo por rol (SOLO para desarrollo)."

    def add_arguments(self, parser):
                parser.add_argument("--clave", required=True)

    def handle(self, *args, **opciones):
        for username, nombre, apellido, rol in DEMO:
            usuario, creado = Usuario.objects.get_or_create(
                username=username,
                defaults={"first_name": nombre, "last_name": apellido, "rol": rol},
            )
            if creado:
                usuario.set_password(opciones["clave"])
                usuario.save()
            self.stdout.write(f"{'Creado' if creado else 'Ya existía'}: {username} ({rol})")
