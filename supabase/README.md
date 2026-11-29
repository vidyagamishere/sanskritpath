# Database

Paste `migrations/*.sql` into the Supabase SQL Editor in filename order, then run `seed.sql`. Lesson rows come from `python content/import.py`, not from this seed.

`letter_mastery` is in the profiles migration because it references `profiles`. Storage buckets are in `20240101000070_storage.sql`.

Run `20240101000080_grants.sql` last, after every table and routine exists. It grants `USAGE` on `public` and privileges on tables, sequences, and routines to `anon`, `authenticated`, and `service_role`, and sets default privileges for objects `postgres` creates later. RLS still controls rows. Re-running it is safe. Without it, the session-pooler `postgres` path leaves the API roles with no table privileges and `content/import.py` fails with `42501` on `languages`.

See `docs/SUPABASE_SETUP.md`.
