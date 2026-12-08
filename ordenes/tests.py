from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.db.models.deletion import ProtectedError
from cuentas.models import Usuario
from clientes.models import Cliente, Equipo
from .models import OrdenServicio


class OrdenTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Usuario.objects.create_user(username='admin', rol=Usuario.Rol.ADMINISTRADOR)
        cls.tecnico = Usuario.objects.create_user(username='tec', rol=Usuario.Rol.TECNICO)
        cls.otro = Usuario.objects.create_user(username='otro', rol=Usuario.Rol.TECNICO)
        cls.jefe = Usuario.objects.create_user(username='jefe', rol=Usuario.Rol.JEFE)
        cls.inactivo = Usuario.objects.create_user(username='inactivo', rol=Usuario.Rol.TECNICO, is_active=False)
        cls.cliente = Cliente.objects.create(nombre='Cliente Uno', ci='123456', telefono='1234567')
        cls.cliente2 = Cliente.objects.create(nombre='Cliente Dos', ci='654321', telefono='7654321')
        cls.equipo = Equipo.objects.create(cliente=cls.cliente, marca='HP', modelo='15')
        cls.equipo2 = Equipo.objects.create(cliente=cls.cliente2, marca='Dell', modelo='X')
        cls.orden = OrdenServicio.objects.create(cliente=cls.cliente, equipo=cls.equipo, tecnico=cls.tecnico, registrado_por=cls.admin, falla='No enciende')

    def datos(self, **cambios):
        return dict(cliente=self.cliente.pk, equipo=self.equipo.pk, tecnico=self.tecnico.pk, falla='Pantalla rota', fecha_recepcion=timezone.localdate().isoformat(), **{}) | cambios

    def crear(self, usuario, **cambios):
        self.client.force_login(usuario)
        return self.client.post(reverse('orden_crear'), self.datos(**cambios))

    def test_creacion(self):
        r = self.crear(self.admin)
        o = OrdenServicio.objects.get(falla='Pantalla rota')
        self.assertRedirects(r, o.get_absolute_url())
        self.assertEqual(o.estado, OrdenServicio.Estado.RECIBIDO)
        self.assertEqual(o.registrado_por, self.admin)
        self.assertNotEqual(o.codigo, self.orden.codigo)

    def test_equipo_ajeno(self):
        self.assertEqual(self.crear(self.admin, equipo=self.equipo2.pk).status_code, 200)
        self.assertEqual(OrdenServicio.objects.count(), 1)

    def test_fecha_futura(self):
        self.crear(self.admin, fecha_recepcion=(timezone.localdate()+timedelta(days=1)).isoformat())
        self.assertEqual(OrdenServicio.objects.count(), 1)

    def test_falla_obligatoria(self):
        self.crear(self.admin, falla='  ')
        self.assertEqual(OrdenServicio.objects.count(), 1)

    def test_tecnico_inactivo(self):
        self.crear(self.admin, tecnico=self.inactivo.pk)
        self.assertEqual(OrdenServicio.objects.count(), 1)

    def test_rol_invalido(self):
        self.crear(self.admin, tecnico=self.jefe.pk)
        self.assertEqual(OrdenServicio.objects.count(), 1)

    def test_jefe_no_crea(self):
        self.assertEqual(self.crear(self.jefe).status_code, 403)

    def test_tecnico_crea_propia(self):
        self.assertEqual(self.crear(self.tecnico).status_code, 302)

    def test_tecnico_no_asigna_otro(self):
        self.crear(self.tecnico, tecnico=self.otro.pk)
        self.assertEqual(OrdenServicio.objects.count(), 1)

    def test_tecnico_no_ve_ajena(self):
        self.client.force_login(self.otro)
        self.assertEqual(self.client.get(self.orden.get_absolute_url()).status_code, 404)
        self.assertEqual(len(self.client.get(reverse('orden_lista')).context['object_list']), 0)
        self.assertEqual(self.client.get(reverse('panel')).context['metricas'][0][1], 0)

    def test_jefe_consulta(self):
        self.client.force_login(self.jefe)
        self.assertEqual(self.client.get(self.orden.get_absolute_url()).status_code, 200)

    def test_anonimo(self):
        for url in (reverse('orden_lista'), reverse('orden_crear'), self.orden.get_absolute_url(), reverse('orden_equipos', args=[self.cliente.pk])):
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_busqueda(self):
        self.client.force_login(self.admin)
        for q in ('Cliente Uno', 'HP', self.orden.numero_visible):
            self.assertEqual(list(self.client.get(reverse('orden_lista'), {'q': q}).context['object_list']), [self.orden])
        self.assertEqual(len(self.client.get(reverse('orden_lista'), {'q': 'inexistente'}).context['object_list']), 0)

    def test_filtro_estado(self):
        self.client.force_login(self.admin)
        self.assertEqual(len(self.client.get(reverse('orden_lista'), {'estado': 'ENTREGADO'}).context['object_list']), 0)

    def test_equipos_cliente(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse('orden_equipos', args=[self.cliente.pk]))
        self.assertEqual([e['id'] for e in r.json()['equipos']], [self.equipo.pk])

    def test_proteger_equipo(self):
        with self.assertRaises(ProtectedError):
            self.equipo.delete()

    def test_estado_no_manipulable(self):
        self.crear(self.admin, estado='ENTREGADO')
        self.assertEqual(OrdenServicio.objects.get(falla='Pantalla rota').estado, 'RECIBIDO')
