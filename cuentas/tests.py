from django.test import TestCase
from django.urls import reverse

from .models import Usuario

R = Usuario.Rol
CLAVE = "ClaveSegura#2026"


def crear(username, rol, **extra):
    return Usuario.objects.create_user(username=username, password=CLAVE, rol=rol, **extra)


class ModeloTests(TestCase):
    def test_rol_por_defecto_es_tecnico(self):
        self.assertEqual(crear("t1", R.TECNICO).rol, R.TECNICO)

    def test_superusuario_queda_como_administrador(self):
        su = Usuario.objects.create_superuser("root", "r@x.com", CLAVE)
        self.assertEqual(su.rol, R.ADMINISTRADOR)

    def test_es_administrador(self):
        self.assertTrue(crear("a1", R.ADMINISTRADOR).es_administrador)
        self.assertFalse(crear("j1", R.JEFE).es_administrador)


class IngresoTests(TestCase):
    def setUp(self):
        crear("tec", R.TECNICO)

    def test_credenciales_validas_abren_el_panel(self):
        r = self.client.post(reverse("login"), {"username": "tec", "password": CLAVE})
        self.assertRedirects(r, reverse("panel"))

    def test_credenciales_incorrectas_se_rechazan(self):
        r = self.client.post(reverse("login"), {"username": "tec", "password": "mala"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_cuenta_deshabilitada_no_ingresa(self):
        crear("off", R.TECNICO, is_active=False)
        r = self.client.post(reverse("login"), {"username": "off", "password": CLAVE})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_panel_exige_sesion(self):
        r = self.client.get(reverse("panel"))
        self.assertRedirects(r, f"{reverse('login')}?next={reverse('panel')}")

    def test_salir_cierra_la_sesion(self):
        self.client.login(username="tec", password=CLAVE)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)


class PermisosPorRolTests(TestCase):
    def setUp(self):
        self.admin = crear("adm", R.ADMINISTRADOR)
        crear("tec", R.TECNICO)
        crear("jef", R.JEFE)

    def test_anonimo_va_al_login(self):
        r = self.client.get(reverse("usuario_lista"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("login"), r.url)

    def test_tecnico_y_jefe_reciben_403(self):
        for u in ("tec", "jef"):
            self.client.login(username=u, password=CLAVE)
            self.assertEqual(self.client.get(reverse("usuario_lista")).status_code, 403)
            self.assertEqual(self.client.get(reverse("usuario_crear")).status_code, 403)
            self.client.logout()

    def test_tecnico_no_puede_crear_por_post(self):
        self.client.login(username="tec", password=CLAVE)
        self.client.post(reverse("usuario_crear"), self.datos("intruso"))
        self.assertFalse(Usuario.objects.filter(username="intruso").exists())

    def test_administrador_ve_la_lista(self):
        self.client.login(username="adm", password=CLAVE)
        r = self.client.get(reverse("usuario_lista"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "tec")

    def test_menu_usuarios_solo_para_administrador(self):
        self.client.login(username="tec", password=CLAVE)
        self.assertNotContains(self.client.get(reverse("panel")), reverse("usuario_lista"))
        self.client.login(username="adm", password=CLAVE)
        self.assertContains(self.client.get(reverse("panel")), reverse("usuario_lista"))

    @staticmethod
    def datos(username, rol=R.TECNICO, clave=CLAVE):
        return {"username": username, "first_name": "Nombre", "last_name": "Apellido",
                "email": "", "rol": rol, "password1": clave, "password2": clave}


class GestionUsuariosTests(TestCase):
    def setUp(self):
        self.admin = crear("adm", R.ADMINISTRADOR)
        self.client.login(username="adm", password=CLAVE)

    def datos(self, username, **extra):
        d = PermisosPorRolTests.datos(username)
        d.update(extra)
        return d

    def test_crear_usuario_con_rol(self):
        r = self.client.post(reverse("usuario_crear"), self.datos("nuevo", rol=R.JEFE))
        self.assertRedirects(r, reverse("usuario_lista"))
        u = Usuario.objects.get(username="nuevo")
        self.assertEqual(u.rol, R.JEFE)
        self.assertTrue(u.check_password(CLAVE))

    def test_usuario_duplicado_no_se_guarda(self):
        r = self.client.post(reverse("usuario_crear"), self.datos("adm"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Usuario.objects.filter(username="adm").count(), 1)

    def test_rol_invalido_se_rechaza(self):
        self.client.post(reverse("usuario_crear"), self.datos("x1", rol="SUPERJEFE"))
        self.assertFalse(Usuario.objects.filter(username="x1").exists())

    def test_faltan_datos_obligatorios(self):
        self.client.post(reverse("usuario_crear"), self.datos("x2", first_name=""))
        self.assertFalse(Usuario.objects.filter(username="x2").exists())

    def test_claves_distintas_se_rechazan(self):
        self.client.post(reverse("usuario_crear"), self.datos("x3", password2="OtraClave#999"))
        self.assertFalse(Usuario.objects.filter(username="x3").exists())

    def test_editar_rol_y_deshabilitar_a_otro(self):
        otro = crear("otro", R.TECNICO, first_name="A", last_name="B")
        r = self.client.post(reverse("usuario_editar", args=[otro.pk]),
                             {"first_name": "A", "last_name": "B", "email": "", "rol": R.JEFE})
        self.assertRedirects(r, reverse("usuario_lista"))
        otro.refresh_from_db()
        self.assertEqual(otro.rol, R.JEFE)
        self.assertFalse(otro.is_active)

    def test_deshabilitado_ya_no_puede_ingresar(self):
        otro = crear("otro", R.TECNICO, first_name="A", last_name="B")
        self.client.post(reverse("usuario_editar", args=[otro.pk]),
                         {"first_name": "A", "last_name": "B", "email": "", "rol": R.TECNICO})
        self.client.logout()
        r = self.client.post(reverse("login"), {"username": "otro", "password": CLAVE})
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(r.status_code, 200)

    def test_administrador_no_puede_deshabilitarse_ni_quitarse_el_rol(self):
        self.admin.first_name, self.admin.last_name = "Ana", "Admin"
        self.admin.save()
        r = self.client.post(reverse("usuario_editar", args=[self.admin.pk]),
                             {"first_name": "Ana", "last_name": "Admin", "email": "", "rol": R.TECNICO})
        self.assertEqual(r.status_code, 200)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.rol, R.ADMINISTRADOR)
        self.assertTrue(self.admin.is_active)
