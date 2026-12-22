# Inicializar la base de UrbanCloud AI (versión Web)

Estos seis SQL crean los esquemas `uc_*` de la versión Web. Pueden ejecutarse en un proyecto Supabase vacío o en uno que ya tenga tablas en `public`: los esquemas nuevos conviven con ellas y los scripts no las tocan. En el Supabase del sitio anterior se ejecutaron y verificaron así el 22/12/2026, con las tablas viejas de `public` intactas.

## Orden en Supabase SQL Editor

Ejecuta cada archivo completo, en este orden, y detente ante cualquier error:

1. [`01_esquemas.sql`](sql/01_esquemas.sql): comprueba que todavía no existan esquemas `uc_*` y crea los seis. Las tablas que haya en `public` no cuentan.
2. [`02_tablas_indices_rls.sql`](sql/02_tablas_indices_rls.sql): 24 tablas, 35 claves foráneas, 13 secuencias identity, índices, restricciones y RLS. Inserta `0005_idempotencia_incidencias` en `uc_integracion.alembic_version`; los scripts son la línea base, así que no vuelvas a aplicar las revisiones Alembic 0001–0005.
3. [`03_datos_iniciales.sql`](sql/03_datos_iniciales.sql): cinco roles de aplicación, áreas, categorías, prioridades, ocho estados, un distrito (Nuevo Chimbote) y la configuración inicial. No crea usuarios ni contraseñas administrativas.
4. [`04_roles_permisos_politicas.sql`](sql/04_roles_permisos_politicas.sql): siete roles SQL de servicio con contraseñas aleatorias distintas, permisos mínimos y 90 políticas RLS. Si un rol ya existe lo reutiliza con una clave nueva y le quita los permisos que tuviera sobre las tablas de `public`. **Copia inmediatamente el resultado final `rol, clave` a un gestor seguro: la tabla de claves es temporal y puede desaparecer al cerrar SQL Editor.** No copies esas claves al repositorio ni a capturas compartidas.
5. [`05_administrador_inicial.sql`](sql/05_administrador_inicial.sql): crea `urbancloudai@gmail.com` como primer Administrador, con una contraseña aleatoria y hash bcrypt mediante `pgcrypto`. Copia la clave devuelta a un gestor seguro y cámbiala después del primer acceso. No hay contraseña fija en Git.
6. [`06_verificar.sql`](sql/06_verificar.sql): la última consulta debe devolver `todo_correcto = true`, además de 24 tablas, 35 claves foráneas, 54 índices, 13 secuencias, 90 políticas, siete roles y los permisos permitidos y denegados. La consulta `tablas_viejas_en_public_se_borran_al_final` es solo informativa: cuenta las tablas del sitio anterior que sigan en `public`.

En **Project Settings → Database → Connect** obtén la conexión del proyecto. Configura en el `.env` privado `DATABASE_URL` con el usuario administrador, solo para ejecutar los scripts, y `UC_IDENTIDAD_DATABASE_URL`, `UC_CATALOGOS_DATABASE_URL`, `UC_INCIDENCIAS_DATABASE_URL`, `UC_FLUJO_DATABASE_URL`, `UC_NOTIFICACIONES_DATABASE_URL`, `UC_AUDITORIA_DATABASE_URL` y `UC_EVENTOS_DATABASE_URL` con las claves del paso 4. Con el pooler compartido, el usuario de cada URL tiene la forma `uc_identidad_app.<project-ref>` (y análogamente para los demás roles). Codifica los caracteres reservados de las contraseñas al formar las URL. En Vercel se usa el pooler de transacciones (puerto 6543); para ejecutar estos scripts conviene el pooler de sesión (puerto 5432).

Seis servicios usan la base con esquemas explícitos. Evidencias y Gateway no abren conexiones SQL. El arranque local usa `python iniciar_local.py` desde un entorno Python propio de la raíz y requiere las URL independientes. Después de instalar los SQL, verifica el inicio de sesión de los cinco roles antes de desplegar.

Esta es una base desde cero para la versión Web: no trae cuentas ni incidencias del sitio anterior. El paso 5 crea únicamente el Administrador inicial. Su hash bcrypt es compatible con la verificación de Identidad y su contraseña aleatoria no aparece en el código. No se crean cuentas de prueba.
