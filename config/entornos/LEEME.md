# Configuración por entorno

UrbanCloud AI se configura **solo con variables de entorno** (principio de la aplicación de 12 factores): el mismo código corre en local y en Vercel y lo único que cambia es la configuración que recibe. No hay valores de un entorno escritos en el código.

| Archivo | Entorno | Dónde viven los valores reales |
|---|---|---|
| `local.env.example` | Equipo de desarrollo | `.env` en la raíz (ignorado por Git) |
| `vercel.env.example` | Vercel (un proyecto por servicio) | Settings > Environment Variables de cada proyecto |

Los `.example` solo contienen nombres y valores de ejemplo; **nunca** claves reales.

## Qué es distinto en cada entorno

| Aspecto | Local | Vercel |
|---|---|---|
| `APP_ENV` | development | production |
| `/docs` (`DOCS_ENABLED`) | activo | apagado |
| Base de datos | PostgreSQL local (scripts `base_datos/sql`) | Supabase (roles `uc_*_app`, pooler de transacciones) |
| Fotos (`STORAGE_BACKEND`) | carpeta `./storage` | Supabase Storage (S3) |
| Correo (`RESEND_API_KEY`) | vacío (no envía) | clave de producción |
| Pool de conexiones | 5 | 1 (`DB_POOL_SIZE`), porque cada instancia de Vercel abre las suyas |
| Cómo se inyectan | `iniciar_local.py` / `compose.yaml` | variables de cada proyecto de Vercel |

## Secretos: qué es independiente y qué se comparte

| Secreto | Dónde debe ser igual |
|---|---|
| `SECRET_KEY` | identidad, incidencias y flujo (cada uno valida las cookies de sesión) |
| `EVIDENCIAS_TOKEN` | incidencias y evidencias |
| `EVENTOS_TOKEN` | los servicios que lo usan |
| `DATABASE_URL` | distinto por servicio: cada uno tiene su propio rol con permisos mínimos y RLS |

Un valor de local nunca se usa en Vercel. Antes de la entrega se cambian las claves usadas durante el desarrollo.

## Eventos asíncronos (`EVENTOS_ASINCRONOS`)

Se entrega con `EVENTOS_ASINCRONOS=false`. Incidencias guarda la notificación y el registro de auditoría en la misma transacción que la incidencia, con los permisos de su propio rol de base de datos. Con `true` haría falta un despachador siempre activo, y Vercel no ejecuta procesos persistentes, así que no se usa.
