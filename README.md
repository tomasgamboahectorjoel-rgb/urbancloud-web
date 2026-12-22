# UrbanCloud AI — versión Web (microservicios en Vercel)

Frontend React/Vite, un Gateway y siete servicios FastAPI sobre un Supabase PostgreSQL (seis esquemas `uc_*`, 24 tablas y un rol SQL por servicio). Esta versión no tiene planes, suscripciones ni pagos: todas las funciones están abiertas y la clasificación con IA usa siempre el nivel básico. Las fotos se guardan en un bucket privado de Supabase Storage y la clasificación usa la API externa del clasificador.

Se publica en `https://www.urbancloudai.site`, con un proyecto de Vercel por servicio (nueve en total, contando el frontend). La versión Nube del mismo producto, con planes y pagos, vive en otra rama y se despliega en Google Cloud y AWS.

## Inicio local

1. Clona el repositorio y entra en la raíz. Instala Python 3.12, Node 22 y pnpm 10.
2. Copia `.env.example` a `.env` y rellena las URL SQL (una por servicio), secretos y S3 **sin añadir el archivo a Git**. Prepara un Supabase o un PostgreSQL con [`base_datos/LEEME.md`](base_datos/LEEME.md) y los SQL [`01–06`](base_datos/sql) (el `06_verificar.sql` se ejecuta al final).
3. Crea un entorno virtual independiente y ejecuta:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r identidad/requirements.txt -r catalogos/requirements.txt -r notificaciones/requirements.txt -r auditoria/requirements.txt -r incidencias/requirements.txt -r asignaciones_flujo/requirements.txt -r evidencias/requirements.txt -r gateway/requirements.txt
cd frontend
pnpm install --frozen-lockfile
cd ..
python iniciar_local.py
```

Abre `http://127.0.0.1:5173`. El arranque usa los roles SQL individuales. `compose.yaml` prepara contenedores y no se validó con Docker.

## Despliegue en Vercel

Cada servicio es un proyecto de Vercel con su carpeta como raíz (`app/main.py` define `app` y `requirements.txt` lista las dependencias). El frontend reenvía `/api/*` al gateway con [`frontend/vercel.json`](frontend/vercel.json). Los nombres de los proyectos y las variables de cada uno están en [`config/entornos/vercel.env.example`](config/entornos/vercel.env.example), y el procedimiento completo, en [`GUIA_DESPLIEGUE_URBANCLOUD_AI.md`](GUIA_DESPLIEGUE_URBANCLOUD_AI.md).

## Versiones

La versión actual es la **2.5.0** y se muestra en el pie de la aplicación. Criterio de numeración: sube el número menor cuando se añaden componentes o funcionalidades (1.0 → 1.1) y el mayor cuando cambia la arquitectura (1.0 → 2.0). La lista de cambios está en [`CHANGELOG.md`](CHANGELOG.md).
