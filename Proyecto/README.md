# Portal escolar

Portal local de gestión escolar hecho con Django y SQLite. La primera etapa permite registrar alumnos, representantes y secciones, consultar la matrícula y tomar asistencia diaria por alumno.

## Iniciar en Windows

1. Instala Python si aún no está instalado.
2. En esta carpeta, instala las dependencias:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Prepara las tablas:

   ```powershell
   python manage.py migrate
   ```

4. Crea una cuenta autorizada para entrar al portal:

   ```powershell
   python manage.py createsuperuser
   ```

5. Ejecuta `iniciar.bat` y abre http://127.0.0.1:8000. Inicia sesión con la cuenta creada. Para detener el servidor, vuelve a la ventana y pulsa `Ctrl+C`.

El inicio aplica las migraciones, pero no crea alumnos de ejemplo. Los datos se guardan en `db.sqlite3`. En el menú Docentes puedes registrar al personal necesario para crear secciones. El administrador técnico de Django sigue disponible en `/admin/`, pero no aparece como parte del portal.

## Sobre el archivo SQL compartido

El archivo de MySQL define tablas y reglas, pero no incluye registros de alumnos. Además, algunas reglas automáticas hacen referencia a tablas y columnas que no coinciden con las definiciones del mismo archivo, así que no debe importarse directamente. Esta aplicación usa SQLite y crea su estructura con migraciones Django. Para asistencia individual se guarda alumno, fecha y estado (presente/ausente), datos que faltan en la tabla de asistencia original.

La primera etapa cubre matrícula, representantes, secciones y asistencia. Los módulos de movimientos, especialistas, ingresos y bitácora aún no están integrados.

## Comandos útiles

```powershell
python manage.py test dashboard
python manage.py migrate
```
