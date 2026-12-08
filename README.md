# Sistema web de servicios técnicos de reparación de computadoras — Potosí
Proyecto académico UATF · Jairo Fernando Rodríguez Mamani · 2026

## Instalación local en Windows
1. Extraiga todo el ZIP. Abra la carpeta servicios_tecnicos.
2. Necesita Python compatible con Django 5.2 (por ejemplo Python 3.12 o 3.13), conexión para instalar dependencias y permiso de escritura.
3. Ejecute INSTALAR.bat. Crea el entorno virtual, instala Django, genera migraciones, aplica cambios, comprueba configuración, ejecuta pruebas y crea cuentas demo si todo pasa.
4. Ejecute INICIAR.bat y abra http://127.0.0.1:8000/.
5. Usuarios de demostración: admin1, tecnico1, jefe1. Clave inicial: Cambiar#12345. Si ya existían, conservan su clave. Solo para uso local de demostración.
6. Para detener: Ctrl+C en la consola. PROBAR.bat repite las pruebas.

## Actualización desde módulo anterior
Detenga el servidor y haga una copia completa de su carpeta anterior. Copie los archivos de esta entrega sobre una copia de su proyecto, sin borrar db.sqlite3, ni las migraciones ya generadas, ni su entorno virtual. Ejecute INSTALAR.bat desde esa carpeta. Nunca copie solamente la base de datos a una instalación con historial de migraciones distinto. Si falla, conserve el respaldo y consulte el mensaje. No use --fake a ciegas.

## Alternativa por terminal
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py makemigrations cuentas clientes ordenes seguimiento
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test -v 2
.venv\Scripts\python.exe manage.py crear_usuarios_demo
.venv\Scripts\python.exe manage.py runserver
```

## Documentación
Consulte MANUAL.md y TECNICO.md. Esta entrega integra los nueve casos de uso, no constituye un despliegue productivo certificado. Django no estuvo disponible en el entorno de preparación; las pruebas de ejecución están pendientes. Se verificó sintaxis Python y ZIP. No se incluyen datos reales.
