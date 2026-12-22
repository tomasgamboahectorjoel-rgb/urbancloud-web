-- Versión Web. Ejecutar en una base sin esquemas uc_.
-- En el Supabase del .site anterior las tablas del monolito viven en public y se dejan como están:
-- los esquemas uc_ conviven con ellas y solo se borran las de public cuando la Web ya funciona.
BEGIN;
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname LIKE 'uc_%') THEN
   RAISE EXCEPTION 'Ya hay esquemas uc_: se requiere una base sin ellos';
 END IF;
END $$;
CREATE SCHEMA uc_identidad;
CREATE SCHEMA uc_catalogos;
CREATE SCHEMA uc_incidencias;
CREATE SCHEMA uc_notificaciones;
CREATE SCHEMA uc_auditoria;
CREATE SCHEMA uc_integracion;
COMMIT;
