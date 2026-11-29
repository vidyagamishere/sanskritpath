# Course content

`courses/sa-en/` is the Sanskrit-through-English course. Units 1 and 2 are playable. Units 3–24 are titles on the roadmap and are imported as coming-soon units.

See `docs/CONTENT_AUTHORING.md` for the importer and an example lesson.

`python content/tools/generate_course.py` rewrites the YAML and `supabase/seed.sql` from `backend/app/data/phonetics.py`. CI validates the YAML, not the generator.
