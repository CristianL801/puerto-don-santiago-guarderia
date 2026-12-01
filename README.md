# Puerto Don Santiago — Guardería náutica

Primera versión local (0.1.0). No es una versión de producción ni debe contener datos reales todavía. La paleta es preliminar, hasta recibir `theme/colors.ts`.

## Ejecutar en Windows (terminal de VS Code)

Requiere Python 3.10 o posterior y conexión a Internet para instalar las dependencias.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1
```

Abrir http://127.0.0.1:8000. Documentación de API: http://127.0.0.1:8000/docs.
Detener con Ctrl+C. No hace falta Live Server. La base local `guarderia.db` se crea automáticamente; los registros persisten al reiniciar. No subirla a GitHub.

## Funciones

- Registro, edición, búsqueda por cliente, lancha, patente y ubicación.
- Contadores, filtros, paginación de 12 tarjetas y diseño adaptable.
- Combustible opcional (0–100), condición, carro, inventario y notas.
- Historial de cada registro y actualización, con fecha; no hay eliminación definitiva.
- Validación de datos y matrícula única; textos de usuario renderizados sin HTML.

## Arquitectura

Frontend HTML/CSS/JS sin dependencias de navegador; FastAPI sirve los archivos y la API REST. SQLAlchemy usa SQLite por defecto. Para usar PostgreSQL, crear `.env` según `.env.example` y configurar `DATABASE_URL` con la cadena de conexión de la base. No colocar credenciales en frontend. El soporte PostgreSQL está previsto pero no probado contra Supabase; será parte de la siguiente etapa. No se migran automáticamente los registros de SQLite al cambiar de base.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

## Pendiente antes de producción

- Confirmar flujo real, campos obligatorios, estados y paleta corporativa.
- Configurar PostgreSQL/Supabase, migraciones, respaldo y recuperación.
- Autenticación y autorización del lado servidor, roles, auditoría por usuario y protección de sesiones.
- Evitar sobrescritura concurrente (control de versión) y probar multiusuario.
- Pruebas de interfaz en navegadores y móviles reales, despliegue HTTPS y validación del puerto.

No exponer esta versión local a Internet: la API todavía no exige autenticación. Usar solamente datos ficticios.
