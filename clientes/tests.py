from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Usuario

from .models import Cliente, Equipo

R = Usuario.Rol
CLAVE = "ClaveSegura#2026"


def usuario(nombre, rol):
    return Usuario.objects.create_user(username=nombre, password=CLAVE, rol=rol)


def cliente(nombre="Juan Pérez", ci="1234567", telefono="71234567"):
    return Cliente.objects.create(nombre=nombre, ci=ci, telefono=telefono)


def equipo(c, **extra):
    datos = dict(cliente=c, tipo="LAPTOP", marca="HP", modelo="Pavilion", numero_serie="")
    datos.update(extra)
    return Equipo.objects.create(**datos)


class ModeloTests(TestCase):
    def test_ci_unico(self):
        from django.core.exceptions import ValidationError
        cliente()
        c2 = Cliente(nombre="Otro", ci="1234567", telefono="70000000")
        with self.assertRaises(ValidationError):
            c2.full_clean()

    def test_telefono_invalido(self):
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            Cliente(nombre="X", ci="9999999", telefono="abc").full_clean()

    def test_serie_vacia_se_puede_repetir(self):
        c = cliente()
        equipo(c)
        equipo(c, modelo="Otro")
        self.assertEqual(c.equipos.count(), 2)

    def test_serie_no_vacia_no_se_repite(self):
        from django.core.exceptions import ValidationError
        c = cliente()
        equipo(c, numero_serie="SN1")
        with self.assertRaises(ValidationError):
            Equipo(cliente=c, tipo="LAPTOP", marca="A", modelo="B", numero_serie="SN1").full_clean()

    def test_cliente_con_equipos_no_se_elimina(self):
        c = cliente()
        equipo(c)
        with self.assertRaises(ProtectedError):
            c.delete()


class PermisosTests(TestCase):
    def setUp(self):
        for n, r in (("adm", R.ADMINISTRADOR), ("tec", R.TECNICO), ("jef", R.JEFE)):
            usuario(n, r)
        self.c = cliente()

    def test_anonimo_va_al_login(self):
        for url in (reverse("cliente_lista"), reverse("cliente_detalle", args=[self.c.pk]), reverse("cliente_crear")):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("login"), r.url)

    def test_todos_los_roles_consultan(self):
        for n in ("adm", "tec", "jef"):
            self.client.login(username=n, password=CLAVE)
            self.assertEqual(self.client.get(reverse("cliente_lista")).status_code, 200)
            self.assertEqual(self.client.get(reverse("cliente_detalle", args=[self.c.pk])).status_code, 200)
            self.client.logout()

    def test_administrador_y_tecnico_registran(self):
        for n in ("adm", "tec"):
            self.client.login(username=n, password=CLAVE)
            self.assertEqual(self.client.get(reverse("cliente_crear")).status_code, 200)
            self.client.logout()

    def test_jefe_no_puede_registrar_ni_editar(self):
        self.client.login(username="jef", password=CLAVE)
        e = equipo(self.c)
        for url in (reverse("cliente_crear"), reverse("cliente_editar", args=[self.c.pk]),
                    reverse("equipo_crear", args=[self.c.pk]), reverse("equipo_editar", args=[e.pk])):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_jefe_no_puede_crear_por_post(self):
        self.client.login(username="jef", password=CLAVE)
        self.client.post(reverse("cliente_crear"), {"nombre": "Intruso", "ci": "7777777", "telefono": "70000000"})
        self.assertFalse(Cliente.objects.filter(ci="7777777").exists())

    def test_botones_de_alta_ocultos_para_el_jefe(self):
        self.client.login(username="jef", password=CLAVE)
        self.assertNotContains(self.client.get(reverse("cliente_lista")), reverse("cliente_crear"))
        self.client.login(username="tec", password=CLAVE)
        self.assertContains(self.client.get(reverse("cliente_lista")), reverse("cliente_crear"))


class RegistroTests(TestCase):
    def setUp(self):
        usuario("tec", R.TECNICO)
        self.client.login(username="tec", password=CLAVE)

    def test_crear_cliente(self):
        r = self.client.post(reverse("cliente_crear"),
                             {"nombre": "Ana Mamani", "ci": "ab-1234", "telefono": "+591 71234567", "email": "", "direccion": ""})
        c = Cliente.objects.get(nombre="Ana Mamani")
        self.assertRedirects(r, reverse("cliente_detalle", args=[c.pk]))
        self.assertEqual(c.ci, "AB-1234")

    def test_ci_duplicado_se_rechaza(self):
        cliente(ci="1234567")
        r = self.client.post(reverse("cliente_crear"), {"nombre": "Otro", "ci": "1234567", "telefono": "70000000"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Cliente.objects.filter(ci="1234567").count(), 1)

    def test_faltan_datos_obligatorios(self):
        self.client.post(reverse("cliente_crear"), {"nombre": "", "ci": "5555555", "telefono": "70000000"})
        self.assertFalse(Cliente.objects.filter(ci="5555555").exists())

    def test_editar_cliente(self):
        c = cliente()
        r = self.client.post(reverse("cliente_editar", args=[c.pk]),
                             {"nombre": "Juan P. Pérez", "ci": "1234567", "telefono": "72222222"})
        self.assertRedirects(r, reverse("cliente_detalle", args=[c.pk]))
        c.refresh_from_db()
        self.assertEqual(c.telefono, "72222222")

    def test_registrar_equipo_queda_vinculado_al_cliente(self):
        c = cliente()
        r = self.client.post(reverse("equipo_crear", args=[c.pk]),
                             {"tipo": "LAPTOP", "marca": "Dell", "modelo": "Inspiron", "numero_serie": "sn-77", "accesorios": "Cargador"})
        self.assertRedirects(r, reverse("cliente_detalle", args=[c.pk]))
        e = c.equipos.get()
        self.assertEqual((e.marca, e.numero_serie), ("Dell", "SN-77"))

    def test_equipo_para_cliente_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("equipo_crear", args=[9999])).status_code, 404)

    def test_serie_duplicada_se_rechaza(self):
        c = cliente()
        equipo(c, numero_serie="SN1")
        r = self.client.post(reverse("equipo_crear", args=[c.pk]),
                             {"tipo": "LAPTOP", "marca": "A", "modelo": "B", "numero_serie": "sn1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Equipo.objects.count(), 1)

    def test_tipo_invalido_se_rechaza(self):
        c = cliente()
        self.client.post(reverse("equipo_crear", args=[c.pk]), {"tipo": "CAFETERA", "marca": "A", "modelo": "B"})
        self.assertEqual(Equipo.objects.count(), 0)

    def test_editar_equipo(self):
        e = equipo(cliente())
        self.client.post(reverse("equipo_editar", args=[e.pk]),
                         {"tipo": "ESCRITORIO", "marca": "HP", "modelo": "Pavilion", "numero_serie": ""})
        e.refresh_from_db()
        self.assertEqual(e.tipo, "ESCRITORIO")


class BusquedaTests(TestCase):
    def setUp(self):
        usuario("tec", R.TECNICO)
        self.client.login(username="tec", password=CLAVE)
        cliente("Ana Mamani", "1111111", "71111111")
        cliente("Luis Choque", "2222222", "72222222")

    def buscar(self, q):
        return self.client.get(reverse("cliente_lista"), {"q": q})

    def test_por_nombre_ci_y_telefono(self):
        for q in ("mamani", "1111111", "7111"):
            r = self.buscar(q)
            self.assertContains(r, "Ana Mamani")
            self.assertNotContains(r, "Luis Choque")

    def test_sin_coincidencias(self):
        self.assertContains(self.buscar("zzz"), "No se encontraron clientes")

    def test_sin_filtro_lista_todos(self):
        r = self.client.get(reverse("cliente_lista"))
        self.assertContains(r, "Ana Mamani")
        self.assertContains(r, "Luis Choque")

    def test_detalle_muestra_equipos(self):
        c = Cliente.objects.get(ci="1111111")
        equipo(c, marca="Lenovo", modelo="ThinkPad")
        self.assertContains(self.client.get(reverse("cliente_detalle", args=[c.pk])), "ThinkPad")
