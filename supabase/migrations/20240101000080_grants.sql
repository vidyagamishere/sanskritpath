-- Restore API access after applying migrations as postgres through the session pooler.
-- That path creates objects owned by postgres and does not copy Supabase's default
-- grants, so PostgREST (anon, authenticated, and service_role) hits
-- SQLSTATE 42501, "permission denied for table ...", before RLS is considered.
-- Row access stays with the policies in 20240101000060_rls.sql. service_role
-- bypasses RLS, which is what the content importer needs.
--
-- GRANT and ALTER DEFAULT PRIVILEGES GRANT are idempotent: running this file
-- again does not error when the privilege is already present.

grant usage on schema public to anon, authenticated, service_role;

grant all privileges on all tables in schema public to anon, authenticated, service_role;
grant all privileges on all sequences in schema public to anon, authenticated, service_role;
grant all privileges on all routines in schema public to anon, authenticated, service_role;

-- Future objects created by postgres (SQL Editor and the session pooler).
alter default privileges for role postgres in schema public
  grant all privileges on tables to anon, authenticated, service_role;

alter default privileges for role postgres in schema public
  grant all privileges on sequences to anon, authenticated, service_role;

alter default privileges for role postgres in schema public
  grant all privileges on routines to anon, authenticated, service_role;
