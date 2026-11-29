# Database

Paste `migrations/*.sql` into the Supabase SQL Editor in filename order, then run `seed.sql`. Lesson rows come from `python content/import.py`, not from this seed.

`letter_mastery` is in the profiles migration because it references `profiles`. Storage buckets are in `20240101000070_storage.sql`.

See `docs/SUPABASE_SETUP.md`.
