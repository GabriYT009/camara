@echo off
cd /d "%~dp0"
python manage.py migrate
if errorlevel 1 (
  echo No se pudo preparar la base de datos. Revisa la instalacion de Django.
  pause
  exit /b 1
)
python manage.py runserver 127.0.0.1:8000
