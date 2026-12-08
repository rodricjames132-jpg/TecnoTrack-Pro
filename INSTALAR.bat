@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=python"
python --version >nul 2>&1
if errorlevel 1 set "PYTHON=py"
if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv .venv
  if errorlevel 1 goto error
)
set "P=.venv\Scripts\python.exe"
"%P%" -m pip install -r requirements.txt
if errorlevel 1 goto error
if exist db.sqlite3 (
  "%P%" -c "import shutil,datetime; shutil.copy2('db.sqlite3','respaldo_'+datetime.datetime.now().strftime('%%Y%%m%%d_%%H%%M%%S')+'.sqlite3')"
  if errorlevel 1 goto error
)
"%P%" manage.py makemigrations cuentas clientes ordenes seguimiento
if errorlevel 1 goto error
"%P%" manage.py migrate
if errorlevel 1 goto error
"%P%" manage.py check
if errorlevel 1 goto error
"%P%" manage.py test -v 2
if errorlevel 1 goto error
"%P%" manage.py crear_usuarios_demo
if errorlevel 1 goto error
echo Instalacion y pruebas completadas. Abra INICIAR.bat.
pause
exit /b 0
:error
echo Error: revise el mensaje anterior. No se iniciara el sistema automaticamente.
pause
exit /b 1
