# Manual técnico y trazabilidad
Arquitectura monolítica modular Django MVT. SQLite local; PostgreSQL opcional mediante DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT y psycopg[binary]. Interfaz HTML/CSS propia, verde azulado, sin CDN obligatorio. No se cambió a Laravel ni se incorporó Bootstrap como dependencia porque las plantillas existentes usan CSS propio.

| CU / HU | Implementación | Pruebas |
|---|---|---|
| 01,02 | cuentas: autenticación, usuarios, roles | cuentas/tests.py |
| 03 | clientes: cliente y equipo | clientes/tests.py |
| 04 | ordenes: recepción y asignación | ordenes/tests.py |
| 05 | seguimiento: Diagnostico | seguimiento/tests.py |
| 06 | seguimiento: DetalleCosto | seguimiento/tests.py |
| 07 | seguimiento: HistorialEstado y services | seguimiento/tests.py |
| 08 | seguimiento: reportes | seguimiento/tests.py |
| 09 | seguimiento: historial | seguimiento/tests.py |

## Modelo de datos
Usuario (AbstractUser, rol, activo); Cliente (CI único, datos de contacto); Equipo (cliente PROTECT, tipo, marca, modelo, serie opcional única); OrdenServicio (cliente, equipo, técnico, autor, UUID único, número visible derivado del PK, falla, fecha, estado); Diagnostico (orden, autor, diagnóstico, pruebas, acciones, fecha); DetalleCosto (orden, autor, tipo, descripción, cantidad positiva, decimal no negativo, fecha); HistorialEstado (orden, autor, anterior, nuevo, observación, fecha). Las relaciones de los registros técnicos son muchos a uno respecto de la orden. Los repuestos se registran como conceptos, no inventario independiente. Los roles y estados son enumeraciones en vez de tablas independientes. Diagnósticos múltiples preservan antecedentes.

## Flujo
```mermaid
flowchart TD
 A[Inicio de sesión] --> B{Rol válido}
 B -->|No| A
 B -->|Sí| C[Panel]
 C --> D[Cliente y equipo]
 D --> E[Orden recibida]
 E --> F[Diagnóstico]
 F --> G[Reparación]
 F --> H[Espera]
 G --> H
 H --> G
 H --> F
 G --> I[Pruebas y costos]
 I --> J[Finalizado]
 J --> K[Entregado]
 K --> L[Historial y reportes]
```
Cada escritura operativa verifica el rol y la asignación; los formularios validan datos, y el cambio de estado y su historial se guardan juntos dentro de una transacción. Los reportes filtran por fecha de recepción y estado; costos en Decimal. Las órdenes previas a esta versión conservan su fecha y autor de recepción, pero no se inventan cambios históricos que nunca se registraron.

## Pruebas y limitaciones
Los casos automatizados cubren autenticación, permisos, formularios, relaciones, importes, estados, historial y reportes. Ejecute PROBAR.bat. No hay evidencia de ejecución de las nuevas pruebas en el entorno de generación. La validación con usuarios reales, rendimiento, concurrencia PostgreSQL y despliegue seguro permanecen pendientes. Para producción configure SECRET_KEY fuerte, DEBUG=0, ALLOWED_HOSTS, HTTPS, cookies seguras, servidor WSGI, respaldo y gestión de dependencias; quite cuentas demo y revise permisos. No exponer runserver.
