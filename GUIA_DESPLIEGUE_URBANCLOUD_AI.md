# Guía de despliegue de UrbanCloud AI — versión Web

Esta guía describe cómo se despliega la versión Web (2.5.0): los servicios de microservicios en Vercel, la base y las fotos en Supabase, y el clasificador de incidencias como servicio externo. No incluye planes, suscripciones ni pagos. La versión Nube del mismo producto (Google Cloud y AWS) está en otra rama.

## Arquitectura

```mermaid
flowchart LR
  N[Navegador] --> F[Frontend React/Vite en Vercel]
  F -->|/api, reenvío de Vercel| G[Gateway FastAPI]
  G --> I[Identidad]
  G --> C[Catálogos]
  G --> Nf[Notificaciones]
  G --> A[Auditoría]
  G --> E[Evidencias]
  G --> R[Incidencias]
  G --> T[Asignaciones/flujo]
  R -->|HTTPS| IA[Clasificador de incidencias]
  R -->|S3 privado| S[Supabase Storage: evidencias-web]
  E -->|S3 privado| S
  E -->|HTTP autorización| R
  C -->|HTTP sesión| I
  Nf -->|HTTP sesión| I
  A -->|HTTP sesión| I
  I & C & Nf & A & R & T --> DB[(Supabase PostgreSQL: 6 esquemas uc_*, 7 roles SQL)]
```

Con `EVENTOS_ASINCRONOS=false`, Incidencias escribe la notificación y la auditoría en la misma transacción, sin llamar a Notificaciones ni a Auditoría por HTTP. Por eso no hay despachador de eventos: Vercel no admite procesos permanentes.

## Inventario operativo

Cada fila es un proyecto de Vercel distinto, con la carpeta indicada como raíz. La URL pública de cada uno es `https://<proyecto>.vercel.app`.

| Proyecto de Vercel | Carpeta | Responsabilidad |
|---|---|---|
| `urbancloud-web-frontend` | `frontend` | SPA, sesión y formularios; reenvía `/api` al gateway. Dominio `www.urbancloudai.site` |
| `urbancloud-web-gateway` | `gateway` | Enrutamiento, cookies y respuestas HTTP |
| `urbancloud-web-identidad` | `identidad` | Cuentas, sesiones, roles y correos de cuenta |
| `urbancloud-web-catalogos` | `catalogos` | Catálogos, configuración administrativa y datos de la institución |
| `urbancloud-web-notificaciones` | `notificaciones` | Avisos y lectura por usuario |
| `urbancloud-web-auditoria` | `auditoria` | Consulta y recepción de eventos auditables |
| `urbancloud-web-evidencias` | `evidencias` | Lectura protegida desde el bucket privado |
| `urbancloud-web-incidencias` | `incidencias` | Reportes, foto, IA y acciones de operación |
| `urbancloud-web-flujo` | `asignaciones_flujo` | Asignación y seguimiento; exportación CSV de incidencias |

Cada servicio HTTP ofrece `GET /health`. Un 200 indica que la función está activa, no que la base o el proveedor externo respondan: verifícalos aparte. La IA es la API externa del clasificador; el Operador conserva la revisión humana de su propuesta.

## Base de datos y Storage

En el proyecto de Supabase, ejecutar en SQL Editor los archivos de [`base_datos/sql`](base_datos/sql) en orden `01_esquemas.sql` a `05_administrador_inicial.sql`, y al final `06_verificar.sql`. Leer [`base_datos/LEEME.md`](base_datos/LEEME.md) antes. El resultado de `06` debe indicar `todo_correcto=true`: 24 tablas (23 de negocio y `alembic_version`) en `uc_identidad`, `uc_catalogos`, `uc_incidencias`, `uc_notificaciones`, `uc_auditoria` y `uc_integracion`, 35 claves foráneas, siete roles SQL, índices y RLS. `04` devuelve las contraseñas aleatorias de los roles de servicio y `05` crea el Administrador inicial y muestra su clave una sola vez. Guardar ambas salidas en un gestor de secretos, nunca en Git ni en capturas, y cambiar la clave inicial al ingresar.

Los esquemas `uc_*` conviven con tablas que ya existan en `public`. En el Supabase del sitio anterior las 24 tablas del monolito siguen en `public`, sin cambios, hasta que se decida borrarlas. Usar la conexión administrativa solo para ejecutar los scripts, nunca en los proyectos de Vercel. Cada servicio usa el rol propio de su `DATABASE_URL`; con el pooler de Supabase el usuario incluye el sufijo del proyecto, y los caracteres reservados de las contraseñas se codifican. `python base_datos/verificar_conexiones.py` hace una lectura de verificación y `python base_datos/validar_sin_bd.py` revisa la estructura de los SQL sin conectar.

Las fotos van en el bucket **privado** `evidencias-web` del mismo Supabase, con el endpoint S3 de Supabase (`S3_BUCKET`, `S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` y `AWS_DEFAULT_REGION`). Son credenciales S3 generadas por Supabase, solo para servidores. El límite de tamaño lo aplican los servicios: 3 MiB la foto del ciudadano y 4 MiB la del técnico, porque Vercel corta las peticiones de más de 4,5 MB. Incidencias sube el objeto y guarda su clave en `uc_incidencias.evidencias_incidencia`; Evidencias pide autorización HTTP a Incidencias antes de leer. No exponer el bucket ni usar disco efímero como fuente en producción.

## Instalación y comprobación local

Requisitos: Git, Python 3.12, Node 22, pnpm 10 y acceso a un PostgreSQL con los scripts 01 a 06. Desde la raíz del checkout:

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r identidad/requirements.txt -r catalogos/requirements.txt -r notificaciones/requirements.txt -r auditoria/requirements.txt -r incidencias/requirements.txt -r asignaciones_flujo/requirements.txt -r evidencias/requirements.txt -r gateway/requirements.txt
cd frontend
pnpm install --frozen-lockfile
pnpm test
pnpm build
cd ..
python base_datos/validar_sin_bd.py
python base_datos/verificar_conexiones.py
python iniciar_local.py
```

Edita el `.env` privado antes de las dos últimas órdenes: URL de la base por rol, secreto de sesión, Resend, IA y S3. React queda en `http://127.0.0.1:5173` y el Gateway en `:8001`. Para las pruebas: `python -m pytest` desde cada carpeta de servicio. Los tests usan bases temporales y dobles. `compose.yaml` prepara contenedores, pero no se ejecutó con Docker.

## Variables y secretos

Las variables de cada proyecto están en [`config/entornos/vercel.env.example`](config/entornos/vercel.env.example), solo con nombres y ejemplos. Resumen:

| Proyecto | Variables clave |
|---|---|
| Identidad | `DATABASE_URL`, `SECRET_KEY`, `APP_ENV`, `FRONTEND_ORIGIN`, `PUBLIC_FRONTEND_URL`, `COOKIE_SAMESITE`, `RESEND_API_KEY`, `EVENTOS_TOKEN`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` |
| Catálogos | `DATABASE_URL`, `IDENTIDAD_URL` |
| Notificaciones y Auditoría | `DATABASE_URL`, `IDENTIDAD_URL`, `EVENTOS_TOKEN` |
| Incidencias | `DATABASE_URL`, `SECRET_KEY`, `STORAGE_BACKEND=s3`, bucket y credenciales S3, `ANALISIS_IA_URL`, `ANALISIS_IA_CLAVE`, `EVIDENCIAS_TOKEN`, `EVENTOS_TOKEN`, `EVENTOS_ASINCRONOS=false` |
| Asignaciones/flujo | `DATABASE_URL`, `SECRET_KEY`, bucket y credenciales S3, `EVIDENCIAS_TOKEN`, `EVENTOS_TOKEN` |
| Evidencias | `AUTORIZACION_URL`, `EVIDENCIAS_TOKEN`, bucket y credenciales S3; sin URL SQL |
| Gateway | URL de los siete servicios, `GATEWAY_TIMEOUT_CONEXION`, `GATEWAY_TIMEOUT_LECTURA` |
| Frontend | ninguna: `vercel.json` reenvía `/api/*` al gateway |

Reglas: `SECRET_KEY` idéntica en Identidad, Incidencias y Flujo, que validan la sesión; `EVIDENCIAS_TOKEN` igual en Incidencias, Flujo y Evidencias; `EVENTOS_TOKEN` igual donde aparece. `APP_ENV=production`, `PUBLIC_FRONTEND_URL` con HTTPS y `FRONTEND_ORIGIN` con los orígenes exactos. Las claves se cargan como variables sensibles de Vercel y no llegan al navegador. Un `GET /health` es liveness, no comprueba dependencias.

## Despliegue en Vercel

1. Crear un proyecto por servicio con su carpeta como raíz. Vercel detecta FastAPI por `requirements.txt` y `app/main.py`; el runtime es Python 3.12.
2. Cargar las variables de cada proyecto (Settings → Environment Variables).
3. Desplegar en este orden, porque cada uno necesita la URL de los anteriores: identidad, catálogos, notificaciones, auditoría, incidencias, flujo, evidencias, gateway y frontend.
4. Asociar `www.urbancloudai.site` al proyecto del frontend; `urbancloudai.site` redirige a `www` con un 308.

El despliegue se hizo con el CLI de Vercel desde cada carpeta, sin conectar el repositorio de Git, así que subir cambios a GitHub no redespliega. Los servicios crean la conexión a la base y los clientes HTTP la primera vez que los necesitan, sin depender del evento de arranque de FastAPI, que Vercel puede no ejecutar. Las funciones son efímeras: pocas conexiones por instancia (`DB_POOL_SIZE=1`, `DB_MAX_OVERFLOW=2` en identidad, incidencias y flujo; 2 más 3 en los demás) y ningún proceso en segundo plano.

## Observabilidad

Los registros de cada función están en el panel de Vercel, en Logs, y el plan Hobby los conserva una hora. Para evidencias de rendimiento y tiempos hay que medir en el momento: no se ha hecho una prueba de carga de la versión Web.

## Aceptación funcional y reversión

Comprobar los cinco roles: registro y acceso; reporte con foto y clasificación de IA real; revisión humana del Operador; asignación del Supervisor; atención del Técnico con foto; cierre, notificaciones, auditoría y acceso autorizado a la foto privada. Probar 401, 403, 404, CSRF y la expiración de sesión, y que un usuario ajeno no lea la foto.

Para volver atrás un despliegue, en Vercel se puede promover el despliegue anterior del proyecto afectado (Deployments → Promote). Para volver al sitio anterior, el monolito, se mueven los dos dominios `.site` de `urbancloud-web-frontend` a `urban-cloud-py-rv36`. Mientras no se borren, las tablas viejas de `public` y el bucket `evidencias` siguen siendo el respaldo de ese sitio.

## Estado de esta entrega (22 de diciembre de 2026, versión 2.5.0)

- **Pruebas automáticas:** 101 pruebas de servicios aprobadas y 3 omitidas (piden PostgreSQL real); 136 de 136 en la interfaz.
- **Base de datos:** los scripts 01 a 06 corren en el Supabase del sitio anterior y `06_verificar` da `todo_correcto=true`.
- **Despliegue:** los nueve proyectos de Vercel están en producción y `www.urbancloudai.site` sirve esta versión.
- **Recorrido completo en Vercel:** 51 de 51 comprobaciones correctas con los cinco roles y la IA real, y las 32 pantallas de los cinco roles abren sin errores.
- **Pendiente o no probado:** el correo real de Resend desde el despliegue final no se probó con una dirección real; el registro público de ciudadanos permite iniciar sesión sin verificar el correo; `compose.yaml` no se validó con Docker; los eventos asíncronos no están activados.
- La integración a `main` requiere revisión de Pull Request; no hacer merge automático.
