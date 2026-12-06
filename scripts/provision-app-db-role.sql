\getenv app_password APP_DB_PASSWORD

BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'guineecare_app') THEN
        CREATE ROLE guineecare_app;
    END IF;

    IF EXISTS (
        SELECT FROM pg_auth_members
        WHERE member = 'guineecare_app'::regrole
    ) OR EXISTS (
        SELECT FROM pg_class
        JOIN pg_namespace ON pg_namespace.oid = pg_class.relnamespace
        WHERE nspname = 'public' AND relowner = 'guineecare_app'::regrole
    ) OR EXISTS (
        SELECT FROM pg_namespace
        WHERE nspname = 'public' AND nspowner = 'guineecare_app'::regrole
    ) OR EXISTS (
        SELECT FROM pg_database
        WHERE datname = current_database() AND datdba = 'guineecare_app'::regrole
    ) THEN
        RAISE EXCEPTION 'guineecare_app must have no role memberships or ownership of application objects';
    END IF;
END
$$;

ALTER ROLE guineecare_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';

SELECT format('GRANT CONNECT ON DATABASE %I TO guineecare_app', current_database())
\gexec
GRANT USAGE ON SCHEMA public TO guineecare_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO guineecare_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO guineecare_app;
REVOKE INSERT, UPDATE, DELETE ON public.alembic_version FROM guineecare_app;

COMMIT;
