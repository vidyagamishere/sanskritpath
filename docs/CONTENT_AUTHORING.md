# Content authoring

Authors edit YAML under `content/courses/sa-en/`. The importer rejects unknown exercise types, missing answers, duplicate slugs, an empty lesson, a published child of an unpublished parent, ASCII digraphs (`aa`, `sh`) in an IAST field, and a virāma in an impossible place.

```bash
python content/import.py --course sa-en --dry-run
python content/import.py --course sa-en --env local
```

`--prune` unpublishes rows whose slugs disappeared. It will not delete an exercise that already has attempts.

Regenerate the seed YAML from the phonetic catalog with `python content/tools/generate_course.py`. The committed YAML is what CI validates.

## Example lesson

```yaml
slug: ls-example
title: अ and आ
lesson_kind: teach
heart_mode: infinite
exercises:
  - slug: ex-a
    type: listen_choice
    tags: [script, listen, introduce]
    payload:
      prompt: {en: "Listen, then pick the letter.", sa: null}
      audio_key: vowel_a
      introduce: true
      script_units: [vowel-a]
      options:
        - {id: a, label: अ, label_iast: a}
        - {id: b, label: आ, label_iast: ā}
        - {id: c, label: इ, label_iast: i}
      correct_option_id: a
      explanation: {en: "अ is the short a, as in alone. आ holds the same sound longer."}
```

`audio_key` must exist in `content/courses/sa-en/audio_keys.yaml`. Put the Devanagari to speak in `text_sa`. `python backend/scripts/pregenerate_audio.py --course sa-en --dry-run` estimates characters and cost at about Rs 6 per 10,000 characters. The same command without `--dry-run` calls Bodhan Indic-Speak (Sanskrit voice Bharati or Aryaman), converts the WAV to MP3, and stores `audio_url`. Google and Azure can still fill the bucket, but they only have Hindi voices.

Tag a minimal pair with `minimal_pair` and `sounds_similar`. Tag a greeting with `conversation`. Tag a “find this letter in a word” item with `find-letter`. Put `lexeme:<slug>` on an exercise, or list `lexemes` on the lesson, so a completed lesson creates review cards.

Do not add source credits or wording adapted from the reference books. Explanations are original.
