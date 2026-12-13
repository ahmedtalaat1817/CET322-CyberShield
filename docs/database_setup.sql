-- Documentation of the provisioning commands used for the dedicated local
-- CyberShield cluster. Run scripts/local_postgres.py setup instead of pasting
-- these statements. Passwords are generated privately by that script and are
-- intentionally omitted here.

CREATE ROLE cybershield_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS;

-- In the setup script, PASSWORD is set through psycopg.sql.Literal using a
-- locally generated secret. No real password is stored in this SQL document.
CREATE ROLE cybershield_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 10;

CREATE DATABASE cybershield OWNER cybershield_owner;
REVOKE ALL ON DATABASE cybershield FROM PUBLIC;
GRANT CONNECT ON DATABASE cybershield TO cybershield_app;

-- The remaining commands run after connecting to cybershield as the setup role.
ALTER SCHEMA public OWNER TO cybershield_owner;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
SET ROLE cybershield_owner;
-- Execute the existing, unchanged schema.sql here.
RESET ROLE;
GRANT USAGE ON SCHEMA public TO cybershield_app;
GRANT SELECT, INSERT ON TABLE public.quiz_results TO cybershield_app;

-- Actual application SQL uses bound values, not string concatenation:
-- INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s) RETURNING *;
-- SELECT * FROM quiz_results WHERE id = %s;

-- Example safe read-only inspection:
SELECT id, score, total, created_at FROM quiz_results ORDER BY created_at DESC;
