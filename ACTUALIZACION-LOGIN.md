# Actualización v0.1.1 — acceso individual

Aplicar sobre v0.1, no sobre v0.2 ni v0.3. Copiar los archivos manteniendo sus rutas. No sustituir la carpeta completa ni borrar `.env`, `.git`, `.venv` o datos existentes. Hacer copia de seguridad o commit previo.

1. Detener Uvicorn. Desde la raíz, instalar `requirements.txt`:
   ` .\.venv\Scripts\python.exe -m pip install -r requirements.txt `
2. Revisar localmente que DATABASE_URL de `.env` sigue apuntando al proyecto Supabase correcto. No compartir la cadena.
3. Crear un perfil de prueba, solo con datos ficticios:
   ` .\.venv\Scripts\python.exe -m backend.gestionar_usuarios crear Admin --nombre Administrador --rol admin --prueba `
   Escribir `0000` dos veces cuando se solicite (no se muestra en pantalla). Se crean las tablas usuarios y sesiones si no existen. No se eliminan registros existentes. En PostgreSQL se activa RLS sin políticas públicas en ambas tablas; el backend usa su conexión directa.
4. Iniciar ` .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 ` y abrir http://127.0.0.1:8000. Probar Admin / 0000, contraseña incorrecta, historial, cierre de sesión y GET /api/lanchas en incógnito (401). Después de cinco fallos se bloquea la cuenta por 15 minutos.
5. Crear más perfiles con el mismo comando, cambiando nombre y rol. Sin `--prueba`, se exige un mínimo de 12 caracteres. Se recomienda una contraseña única y aleatoria.

Comandos adicionales (anteponer `.\.venv\Scripts\python.exe -m backend.gestionar_usuarios`):
- `listar`
- `clave Admin` (solicita una nueva contraseña; revoca sesiones y habilita acceso de producción si no se usa --prueba)
- `desactivar operario1` (revoca sesiones)
- `activar operario1`

Los perfiles marcados como prueba se rechazan si APP_ENV=production o VERCEL está definido. En producción se debe usar HTTPS, configurar APP_ENV=production, revisar RLS también para lanchas e historial y completar las pruebas de seguridad y carga. No publicar el proyecto todavía. Los roles se guardan pero tienen las mismas operaciones sobre lanchas en esta versión. El bloqueo es por cuenta, no por IP; falta limitación global y verificación en la infraestructura real. Las sesiones expiran a las 12 horas. No hay registro público ni recuperación de contraseña por correo: el administrador técnico cambia las claves por terminal.

Pruebas automatizadas con SQLite aislado: ` .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt ` y ` .\.venv\Scripts\python.exe -m pytest -q `. Se cubren flujos de lanchas, seguridad y perfiles/expiración. No se ha probado contra tu instancia real de Supabase ni en navegadores físicos.
