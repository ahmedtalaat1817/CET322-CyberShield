SELECT version();
SELECT current_database() AS database, current_user AS app_role, current_timestamp AS captured_at;
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'quiz_results'
ORDER BY ordinal_position;
SELECT conname, pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid = 'public.quiz_results'::regclass
ORDER BY conname;
SELECT id, score, total, created_at
FROM public.quiz_results
ORDER BY created_at DESC
LIMIT 12;
SELECT count(*) AS saved_attempts, count(DISTINCT id) AS independent_references
FROM public.quiz_results;
SELECT has_table_privilege(current_user, 'public.quiz_results', 'SELECT') AS can_select,
       has_table_privilege(current_user, 'public.quiz_results', 'INSERT') AS can_insert,
       has_table_privilege(current_user, 'public.quiz_results', 'UPDATE') AS can_update,
       has_table_privilege(current_user, 'public.quiz_results', 'DELETE') AS can_delete,
       has_schema_privilege(current_user, 'public', 'CREATE') AS can_create_tables;
SELECT rolsuper, rolcreatedb, rolcreaterole
FROM pg_roles WHERE rolname = current_user;
