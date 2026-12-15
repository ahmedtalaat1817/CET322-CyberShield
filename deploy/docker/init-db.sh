#!/bin/sh
set -eu
export CYBERSHIELD_APP_PASSWORD="$(cat /run/secrets/app_password)"
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password CYBERSHIELD_APP_PASSWORD
CREATE ROLE cybershield_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE cybershield_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 10 PASSWORD :'app_password';
ALTER DATABASE cybershield OWNER TO cybershield_owner;
REVOKE ALL ON DATABASE cybershield FROM PUBLIC;
GRANT CONNECT ON DATABASE cybershield TO cybershield_app;
ALTER SCHEMA public OWNER TO cybershield_owner;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
SET ROLE cybershield_owner;
\i /opt/cybershield/schema.sql
RESET ROLE;
GRANT USAGE ON SCHEMA public TO cybershield_app;
GRANT SELECT, INSERT ON TABLE public.quiz_results TO cybershield_app;
SQL
unset CYBERSHIELD_APP_PASSWORD
