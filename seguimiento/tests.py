from django.test import TestCase
from django.urls import reverse
from cuentas.models import Usuario
from clientes.models import Cliente, Equipo
from ordenes.models import OrdenServicio
from .models import Diagnostico, DetalleCosto, HistorialEstado
from .services import total_orden
from decimal import Decimal

class SeguimientoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Usuario.objects.create_user(username='admin',rol='ADMINISTRADOR')
        cls.tec = Usuario.objects.create_user(username='tec',rol='TECNICO')
        cls.otro = Usuario.objects.create_user(username='otro',rol='TECNICO')
        cls.jefe = Usuario.objects.create_user(username='jefe',rol='JEFE')
        c = Cliente.objects.create(nombre='Cliente',ci='123456',telefono='1234567')
        cls.e = Equipo.objects.create(cliente=c,marca='HP',modelo='15')
        cls.o = OrdenServicio.objects.create(cliente=c,equipo=cls.e,tecnico=cls.tec,registrado_por=cls.admin,falla='Falla')
    def setUp(self): self.client.force_login(self.tec)
    def post(self,operacion,**data): return self.client.post(reverse('orden_operacion',args=[self.o.pk,operacion]),data)
    def diagnostico(self): return self.post('diagnostico',diagnostico='Falla de disco',pruebas='SMART',acciones='Reemplazar')
    def estado(self,nuevo,observacion=''): return self.post('estado',nuevo=nuevo,observacion=observacion)
    def costo(self,**kw): return self.post('costo',**(dict(tipo='REPUESTO',descripcion='Disco',cantidad=2,costo_unitario='12.50')|kw))
    def test_diagnostico(self):
        self.assertEqual(self.diagnostico().status_code,302)
        self.assertEqual(Diagnostico.objects.get().autor,self.tec)
    def test_diagnostico_incompleto(self):
        self.post('diagnostico',diagnostico='X'); self.assertFalse(Diagnostico.objects.exists())
    def test_total(self):
        self.assertEqual(self.costo().status_code,302); self.costo(tipo='MANO',cantidad=1,costo_unitario='5.25')
        self.assertEqual(total_orden(self.o),Decimal('30.25'))
    def test_costo_negativo(self):
        self.costo(costo_unitario='-1'); self.assertFalse(DetalleCosto.objects.exists())
    def test_cantidad_cero(self):
        self.costo(cantidad=0); self.assertFalse(DetalleCosto.objects.exists())
    def test_salto(self):
        self.estado('ENTREGADO'); self.o.refresh_from_db(); self.assertEqual(self.o.estado,'RECIBIDO')
    def test_espera_observacion(self):
        self.estado('DIAGNOSTICO'); self.estado('ESPERA'); self.o.refresh_from_db(); self.assertEqual(self.o.estado,'DIAGNOSTICO')
    def test_finalizar_sin_diagnostico(self):
        self.estado('DIAGNOSTICO'); self.estado('REPARACION'); self.estado('FINALIZADO'); self.o.refresh_from_db(); self.assertEqual(self.o.estado,'REPARACION')
    def test_ciclo_completo(self):
        self.diagnostico()
        for s in ('DIAGNOSTICO','ESPERA','REPARACION','FINALIZADO','ENTREGADO'): self.assertEqual(self.estado(s,'Prueba').status_code,302)
        self.o.refresh_from_db(); self.assertEqual(self.o.estado,'ENTREGADO'); self.assertEqual(HistorialEstado.objects.count(),5)
        self.assertEqual(self.costo().status_code,403)
    def test_otro_tecnico(self):
        self.client.force_login(self.otro); self.assertEqual(self.diagnostico().status_code,404)
    def test_jefe_no_edita(self):
        self.client.force_login(self.jefe); self.assertEqual(self.diagnostico().status_code,403)
    def test_admin_no_edita(self):
        self.client.force_login(self.admin); self.assertEqual(self.costo().status_code,403)
    def test_reportes(self):
        self.costo(); self.client.force_login(self.jefe); r=self.client.get(reverse('reportes')); self.assertEqual(r.status_code,200); self.assertEqual(r.context['total'],Decimal('25'))
        self.assertEqual(len(self.client.get(reverse('reportes'),{'estado':'ENTREGADO'}).context['ordenes']),0)
    def test_reportes_tecnico(self): self.assertEqual(self.client.get(reverse('reportes')).status_code,403)
    def test_historial(self): self.assertEqual(list(self.client.get(reverse('historial'),{'equipo':self.e.pk}).context['ordenes']),[self.o])
    def test_historial_ajeno(self):
        self.client.force_login(self.otro); self.assertEqual(self.client.get(reverse('historial'),{'equipo':self.e.pk}).status_code,404)
    def test_detalle(self): self.assertContains(self.client.get(self.o.get_absolute_url()),'Repuestos y costos')
