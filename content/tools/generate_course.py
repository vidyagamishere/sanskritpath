#!/usr/bin/env python3
"""Write the original Units 1–2 YAML, catalogs, and supabase/seed.sql.

The YAML files are what the importer reads. Re-run this after editing the
catalog in backend/app/data/phonetics.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.phonetics import BY_SLUG, SCRIPT_UNITS  # noqa: E402

CONTENT = ROOT / "content"
AUDIO: dict[str, dict] = {}


def audio(key: str, text: str, kind: str) -> str:
    AUDIO[key] = {"audio_key": key, "text_sa": text, "kind": kind, "source": "tts:pending", "license": "pending-tts"}
    return key


class Item:
    def __init__(self, glyph, iast, slugs, key, approx, explain, text=None):
        self.glyph = glyph
        self.iast = iast
        self.slugs = slugs
        self.key = key
        self.approx = approx
        self.explain = explain
        self.text = text or glyph
        audio(key, self.text, "letter")


def from_slug(slug: str) -> Item:
    row = BY_SLUG[slug]
    return Item(row["glyph"], row["iast"], [slug], row["audio_key"], row["approx_en"], row["contrast_note"] or row["approx_en"])


def syllable(glyph, iast, slugs, key, explain) -> Item:
    return Item(glyph, iast, slugs, key, iast, explain, glyph)


def opt(oid, label, iast=None):
    row = {"id": oid, "label": label}
    if iast:
        row["label_iast"] = iast
    return row


def exercise(slug, kind, payload, tags):
    return {"slug": slug, "type": kind, "xp": 10, "difficulty": 1, "tags": tags, "payload": payload}


def _unique(rows: list[Item]) -> list[Item]:
    found: list[Item] = []
    seen: set[str] = set()
    for row in rows:
        if row.glyph in seen:
            continue
        found.append(row)
        seen.add(row.glyph)
    return found


def _distractors(item: Item, pool: list[Item], count: int = 2, exclude: list[Item] | None = None) -> list[Item]:
    banned = {item.glyph, *((other.glyph for other in (exclude or [])))}
    found: list[Item] = []
    fallback: list[Item] = []
    for slug in ("vowel-a", "vowel-aa", "vowel-i", "vowel-u", "cons-ka"):
        if slug in BY_SLUG:
            fallback.append(from_slug(slug))
    for other in list(pool) + fallback:
        if other.glyph in banned:
            continue
        found.append(other)
        banned.add(other.glyph)
        if len(found) == count:
            break
    return found[:count]


def _with_tag(row: dict, *tags: str) -> dict:
    current = list(row.get("tags") or [])
    for tag in tags:
        if tag not in current:
            current.append(tag)
    row["tags"] = current
    return row


def recognize(slug, item: Item, pool: list[Item], introduce: bool):
    others = _distractors(item, pool)
    options = [opt("a", item.iast, item.iast)]
    for oid, other in zip("bc", others, strict=False):
        options.append(opt(oid, other.iast, other.iast))
    payload = {
        "prompt": {"en": f"What sound does {item.glyph} make?", "sa": item.glyph},
        "glyph": item.glyph,
        "iast": item.iast,
        "audio_key": item.key,
        "script_units": item.slugs,
        "introduce": introduce,
        "options": options,
        "correct_option_id": "a",
        "explanation": {"en": f"{item.glyph} ({item.iast}) — {item.approx}. {item.explain}"},
    }
    return exercise(slug, "script_recognize", payload, ["script", "introduce"] if introduce else ["script"])


def listen_choice(slug, item: Item, pool: list[Item], minimal: Item | None = None):
    others = _distractors(item, pool, exclude=[minimal] if minimal else None)
    labels = [item, *others][:3]
    if minimal and minimal.glyph != item.glyph:
        labels = [item, minimal, *others][:3]
    payload = {
        "prompt": {"en": "Listen, then pick the letter.", "sa": None},
        "audio_key": item.key,
        "script_units": item.slugs + (minimal.slugs if minimal else []),
        "options": [opt(oid, row.glyph, row.iast) for oid, row in zip("abc", labels, strict=False)],
        "correct_option_id": "a",
        "explanation": {"en": f"You heard {item.glyph} ({item.iast}): {item.approx}."},
    }
    tags = ["script", "listen", "listen_choice"]
    if minimal:
        tags += ["minimal_pair", "sounds_similar"]
        payload["prompt"]["en"] = f"These sounds are easy to mix up. Which one is {item.iast}?"
        payload["explanation"]["en"] = item.explain
    return exercise(slug, "listen_choice", payload, tags)


def listen_type(slug, item: Item):
    payload = {
        "prompt": {"en": "Listen and type the letter. Devanagari or IAST both count.", "sa": None},
        "audio_key": item.key,
        "input": "type",
        "expected_script": "either",
        "script_units": item.slugs,
        "accepted_answers": [item.glyph],
        "accepted_iast": [item.iast],
        "hints": [f"It is {item.approx}."],
        "explanation": {"en": f"{item.glyph} is {item.iast}. {item.approx}."},
    }
    return exercise(slug, "listen_type", payload, ["script", "listen", "listen_type"])


def trace(slug, item: Item, pool: list[Item]):
    others = _distractors(item, pool)
    options = [opt("a", item.glyph, item.iast)]
    for oid, other in zip("bc", others, strict=False):
        options.append(opt(oid, other.glyph, other.iast))
    payload = {
        "prompt": {"en": "Watch the strokes, then choose the shape you just followed.", "sa": None},
        "glyph": item.glyph,
        "iast": item.iast,
        "mode": "reveal_then_recognize",
        "audio_key": item.key,
        "script_units": item.slugs,
        "options": options,
        "correct_option_id": "a",
        "explanation": {"en": f"That shape is {item.glyph} ({item.iast}). {item.approx}."},
    }
    return exercise(slug, "script_trace", payload, ["script", "trace"])


def match(slug, rows: list[Item]):
    unique = _unique(rows)[:5]
    pairs = [{"left": row.glyph, "left_iast": row.iast, "right": row.approx, "audio_key": row.key} for row in unique]
    payload = {
        "prompt": {"en": "Match each letter to its sound.", "sa": None},
        "script_units": [slug for row in unique for slug in row.slugs],
        "pairs": pairs,
        "explanation": {"en": "Say each one aloud as you match it. The short line under a new letter is its sound."},
    }
    return exercise(slug, "match_pairs", payload, ["script", "match"])


def review_listen(slug, item: Item, pool: list[Item]):
    row = listen_choice(slug, item, pool)
    row["payload"]["prompt"]["en"] = "Review. Listen, then pick a letter you already know."
    return _with_tag(row, "review")


def review_recognize(slug, item: Item, pool: list[Item]):
    row = recognize(slug, item, pool, False)
    row["payload"]["prompt"]["en"] = f"Review. What sound does {item.glyph} make?"
    return _with_tag(row, "review")


def lesson_for(slug, title, items: list[Item], pool: list[Item], heart="infinite", kind="teach", review: list[Item] | None = None):
    prior = [row for row in (review or []) if all(row.glyph != item.glyph for item in items)]
    # Prefer already-learned letters as distractors, then the rest of the pool.
    mixed = _unique([*prior, *pool])
    neighbors = [row for row in mixed if all(row.glyph != item.glyph for item in items)][:2]
    if len(items) == 1:
        item = items[0]
        exercises = [
            recognize(f"{slug}-1", item, mixed, True),
            listen_choice(f"{slug}-2", item, mixed),
            _with_tag(trace(f"{slug}-3", item, mixed), "slot-practice"),
        ]
        if prior:
            exercises.append(review_listen(f"{slug}-4", prior[-1], mixed))
        if len(prior) > 1:
            exercises.append(review_recognize(f"{slug}-5", prior[-2], mixed))
        exercises.append(_with_tag(match(f"{slug}-6", [item, *prior[-2:], *neighbors]), "slot-closer"))
    else:
        first, second = items[0], items[1]
        # Interleave the two new letters (2-3 types each) instead of drilling one
        # letter four times in a row, then the other.
        exercises = [
            recognize(f"{slug}-1", first, mixed, True),
            listen_choice(f"{slug}-2", first, mixed),
            recognize(f"{slug}-3", second, mixed, True),
            _with_tag(trace(f"{slug}-4", first, mixed), "slot-practice"),
            _with_tag(listen_choice(f"{slug}-5", second, mixed, first), "slot-contrast"),
            listen_type(f"{slug}-6", second),
        ]
        if prior:
            exercises.append(review_listen(f"{slug}-7", prior[-1], mixed))
        exercises.append(_with_tag(match(f"{slug}-8", [first, second, *prior[-1:], *neighbors]), "slot-closer"))
    return {
        "slug": slug,
        "title": title,
        "sort_order": 1,
        "lesson_kind": kind,
        "heart_mode": heart,
        "exercises": exercises,
    }


def chunk(rows: list[Item], size: int = 2) -> list[list[Item]]:
    return [rows[index : index + size] for index in range(0, len(rows), size)]


def skill(slug, title, color, items: list[Item], pool: list[Item], order: int, checkpoint=False, learned: list[Item] | None = None):
    lessons = []
    prior = learned if learned is not None else []
    groups = chunk(items) or [[]]
    for index, group in enumerate(groups, start=1):
        title_bits = " ".join(item.glyph for item in group)
        built = lesson_for(
            f"ls-{slug}-{index}",
            title_bits,
            group,
            pool,
            heart="standard" if checkpoint else "infinite",
            kind="checkpoint" if checkpoint else "teach",
            review=list(prior),
        )
        built["sort_order"] = index
        lessons.append(built)
        prior.extend(group)
    return {
        "slug": slug,
        "title": title,
        "sort_order": order,
        "color": color,
        "icon_key": slug,
        "is_checkpoint": checkpoint,
        "is_published": True,
        "lessons": lessons,
    }


def replace_slot(skill_row, lesson_index, tag, replacement):
    exercises = skill_row["lessons"][lesson_index]["exercises"]
    for index, row in enumerate(exercises):
        if tag in (row.get("tags") or []):
            exercises[index] = _with_tag(replacement, tag)
            return
    raise KeyError(f"Lesson {lesson_index} of {skill_row.get('slug')} has no {tag} slot")


def conversation(slug, prompt, sa, audio_key, options, correct, explanation, units):
    audio(audio_key, sa, "sentence")
    return exercise(
        slug,
        "listen_choice",
        {
            "prompt": {"en": prompt, "sa": sa},
            "audio_key": audio_key,
            "script_units": units,
            "options": options,
            "correct_option_id": correct,
            "explanation": {"en": explanation},
        },
        ["conversation", "script", "listen"],
    )


def build_units():
    vowels = [from_slug(slug) for slug in ["vowel-a", "vowel-aa", "vowel-i", "vowel-ii", "vowel-u", "vowel-uu", "vowel-e", "vowel-ai", "vowel-o", "vowel-au", "vowel-r"]]
    rare = [from_slug(slug) for slug in ["vowel-rr", "vowel-l"]]
    marks = [
        syllable("अं", "aṃ", ["vowel-a", "mark-anusvara"], "syll_am", "अं adds the nasal mark ं to अ."),
        syllable("अः", "aḥ", ["vowel-a", "mark-visarga"], "syll_ah", "अः ends with visarga, a soft echo of breath."),
        syllable("अँ", "am̐", ["vowel-a", "mark-candrabindu"], "syll_acandra", "अँ nasalizes the vowel itself."),
        syllable("क्", "k", ["cons-ka", "mark-virama"], "syll_k_halant", "क् is क with the short a taken away."),
    ]
    matras = [
        syllable("का", "kā", ["cons-ka", "matra-aa"], "syll_kaa", "का uses ा, the long ā sign. का is kā, not ka."),
        syllable("कि", "ki", ["cons-ka", "matra-i"], "syll_ki", "कि uses ि. The sign is written before क, but you say it after: ki."),
        syllable("की", "kī", ["cons-ka", "matra-ii"], "syll_kii", "की is the long ī sign. Hold it longer than कि."),
        syllable("कु", "ku", ["cons-ka", "matra-u"], "syll_ku", "कु writes short u under the consonant."),
    ]
    pool_v = vowels + rare + marks + matras
    learned_v: list[Item] = []
    unit1_skills = [
        skill("sk-vowels-a-i", "अ आ इ ई", "#2B8A6E", vowels[:4], pool_v, 1, learned=learned_v),
        skill("sk-vowels-u-au", "उ ऊ ए ऐ ओ औ", "#1F6F5B", vowels[4:10], pool_v, 2, learned=learned_v),
        skill("sk-r-and-marks", "ऋ and the marks", "#0F3D33", [vowels[10], *marks, *rare], pool_v, 3, learned=learned_v),
        skill("sk-matra-preview", "A first look at vowel signs", "#E07A3D", matras, pool_v, 4, learned=learned_v),
        skill("sk-vowels-checkpoint", "Checkpoint: vowels", "#D4A017", [vowels[0], vowels[1], vowels[4], vowels[6]], pool_v, 5, checkpoint=True, learned=learned_v),
    ]
    replace_slot(
        unit1_skills[0],
        0,
        "slot-closer",
        conversation(
            "ex-conv-aam",
            "Sītā answers a small question with one warm word: yes. Which line is it?",
            "आम्",
            "sent_aam",
            [opt("a", "आम्", "ām"), opt("b", "अ", "a"), opt("c", "इ", "i")],
            "a",
            "आम् (ām) is a gentle yes. The long आ is the vowel you just practiced.",
            ["vowel-aa", "cons-ma", "mark-anusvara"],
        ),
    )
    replace_slot(
        unit1_skills[0],
        0,
        "slot-practice",
        exercise(
            "ex-find-a",
            "multiple_choice",
            {
                "prompt": {"en": "The word अस्ति begins with a vowel you know. Which letter is first?", "sa": "अस्ति"},
                "glyph": "अ",
                "audio_key": audio("word_asti", "अस्ति", "word"),
                "script_units": ["vowel-a"],
                "options": [opt("a", "a", "a"), opt("b", "ā", "ā"), opt("c", "i", "i")],
                "correct_option_id": "a",
                "explanation": {"en": "अस्ति starts with अ. You do not need to read the whole word yet."},
            },
            ["script", "find-letter"],
        ),
    )
    replace_slot(
        unit1_skills[1],
        2,
        "slot-closer",
        conversation(
            "ex-conv-om",
            "A devotee begins a quiet prayer with one syllable. Which line is it?",
            "ॐ",
            "sent_om",
            [opt("a", "ॐ", "oṃ"), opt("b", "ए", "e"), opt("c", "अ", "a")],
            "a",
            "ॐ (om) opens many traditional recitations. It begins with the vowel ओ.",
            ["vowel-o", "mark-anusvara"],
        ),
    )
    replace_slot(
        unit1_skills[2],
        0,
        "slot-closer",
        conversation(
            "ex-conv-namah",
            "Choose the short word of reverence you hear. It ends with a soft breath.",
            "नमः",
            "sent_namah",
            [opt("a", "नमः", "namaḥ"), opt("b", "अः", "aḥ"), opt("c", "आम्", "ām")],
            "a",
            "नमः (namaḥ) ends with visarga, the sign ः. You will meet it again inside नमस्ते.",
            ["cons-na", "cons-ma", "mark-visarga"],
        ),
    )
    replace_slot(
        unit1_skills[3],
        0,
        "slot-practice",
        exercise(
            "ex-find-aa",
            "multiple_choice",
            {
                "prompt": {
                    "en": "This name is राम (rāma). The long ā you know is the sign ा in the middle. Which vowel sound is that?",
                    "sa": "राम",
                },
                "audio_key": audio("word_rama", "राम", "word"),
                "script_units": ["matra-aa", "cons-ra", "cons-ma"],
                "options": [opt("a", "ā", "ā"), opt("b", "i", "i"), opt("c", "u", "u")],
                "correct_option_id": "a",
                "explanation": {"en": "राम holds the long ā you practiced, written with ा. This is a preview, not a reading test."},
            },
            ["script", "find-letter"],
        ),
    )
    replace_slot(
        unit1_skills[4],
        0,
        "slot-closer",
        conversation(
            "ex-conv-namaste",
            "Rāma greets Sītā. Choose his greeting.",
            "नमस्ते",
            "sent_namaste",
            [opt("a", "नमस्ते", "namaste"), opt("b", "आम्", "ām"), opt("c", "अस्ति", "asti")],
            "a",
            "नमस्ते (namaste) is a respectful greeting. The ए you learned sits in the last syllable.",
            ["cons-na", "cons-ma", "cons-sa", "cons-ta", "matra-e"],
        ),
    )
    unit1 = {
        "slug": "unit-script-vowels",
        "title": "The vowels",
        "description": "Meet the Sanskrit svaras, then hear them inside a few short traditional greetings.",
        "sort_order": 1,
        "is_published": True,
        "skills": unit1_skills,
    }

    rows = {
        "ka": ["cons-ka", "cons-kha", "cons-ga", "cons-gha", "cons-nga"],
        "ca": ["cons-ca", "cons-cha", "cons-ja", "cons-jha", "cons-nya"],
        "tta": ["cons-tta", "cons-ttha", "cons-dda", "cons-ddha", "cons-nna"],
        "ta": ["cons-ta", "cons-tha", "cons-da", "cons-dha", "cons-na"],
        "pa": ["cons-pa", "cons-pha", "cons-ba", "cons-bha", "cons-ma"],
        "ya": ["cons-ya", "cons-ra", "cons-la", "cons-va", "cons-sha", "cons-ssa", "cons-sa", "cons-ha"],
    }
    colors = ["#2B8A6E", "#1F6F5B", "#0F3D33", "#E07A3D", "#C64B4B", "#D4A017"]
    titles = {
        "ka": "क ख ग घ ङ",
        "ca": "च छ ज झ ञ",
        "tta": "ट ठ ड ढ ण",
        "ta": "त थ द ध न",
        "pa": "प फ ब भ म",
        "ya": "य र ल व श ष स ह",
    }
    consonant_items = {key: [from_slug(slug) for slug in slugs] for key, slugs in rows.items()}
    pool_c = [item for group in consonant_items.values() for item in group]
    unit2_skills = []
    learned_c: list[Item] = list(vowels[:4])
    for index, key in enumerate(["ka", "ca", "tta", "ta", "pa", "ya"], start=1):
        unit2_skills.append(skill(f"sk-{key}-row", titles[key], colors[index - 1], consonant_items[key], pool_c, index, learned=learned_c))
    similar_items = [from_slug("cons-ta"), from_slug("cons-tta"), from_slug("cons-sa"), from_slug("cons-sha")]
    similar = skill("sk-sounds-similar", "Sounds that are easy to mix up", "#8C3A3A", similar_items, pool_c, 7, learned=learned_c)
    # A three-way स श ष drill in the contrast slot of the second lesson.
    replace_slot(
        similar,
        1,
        "slot-contrast",
        listen_choice("ex-ssa-trio", from_slug("cons-ssa"), [from_slug("cons-sa"), from_slug("cons-sha"), from_slug("cons-ssa")], from_slug("cons-sa")),
    )
    unit2_skills.append(similar)
    unit2_skills.append(skill("sk-ka-matras", "Mātrās on क", "#2B8A6E", matras, pool_c + matras, 8, learned=learned_c))
    unit2_skills.append(_words_skill())
    unit2_skills.append(_sentence_skill())
    unit2_skills.append(
        skill("sk-consonants-checkpoint", "Checkpoint: consonants", "#D4A017", pool_c[:4], pool_c, 11, checkpoint=True, learned=learned_c)
    )
    unit2 = {
        "slug": "unit-script-consonants",
        "title": "The consonants and first words",
        "description": "Read the vyañjana rows, keep similar sounds apart, and try a few short traditional sentences.",
        "sort_order": 2,
        "is_published": True,
        "skills": unit2_skills,
    }
    return [unit1, unit2]


def _words_skill():
    words = [
        ("राम", "rāma", "Rāma, a traditional name", "word_rama", ["cons-ra", "matra-aa", "cons-ma"]),
        ("सीता", "sītā", "Sītā, a traditional name", "word_sita", ["cons-sa", "matra-ii", "cons-ta", "matra-aa"]),
        ("कमल", "kamala", "lotus", "word_kamala", ["cons-ka", "cons-ma", "cons-la"]),
        ("गुरु", "guru", "teacher", "word_guru", ["cons-ga", "matra-u", "cons-ra", "matra-u"]),
        ("फलम्", "phalam", "a fruit", "word_phalam", ["cons-pha", "cons-la", "cons-ma", "mark-virama"]),
        ("जलम्", "jalam", "water", "word_jalam", ["cons-ja", "cons-la", "cons-ma", "mark-virama"]),
        ("गृहम्", "gṛham", "house", "word_grham", ["cons-ga", "matra-r", "cons-ha", "cons-ma", "mark-virama"]),
        ("पुस्तकम्", "pustakam", "book", "word_pustakam", ["cons-pa", "matra-u", "cons-sa", "cons-ta", "cons-ka", "cons-ma", "mark-virama"]),
    ]
    for glyph, _iast, _gloss, key, _slugs in words:
        audio(key, glyph, "word")
    exercises = []
    for index, (glyph, iast, gloss, key, slugs) in enumerate(words[:4], start=1):
        exercises.append(
            exercise(
                f"ex-word-{index}",
                "listen_choice",
                {
                    "prompt": {"en": "Which word did you hear?", "sa": glyph},
                    "audio_key": key,
                    "script_units": slugs,
                    "options": [
                        opt("a", glyph, iast),
                        opt("b", words[(index) % 4][0], words[(index) % 4][1]),
                        opt("c", words[(index + 1) % 4][0], words[(index + 1) % 4][1]),
                    ],
                    "correct_option_id": "a",
                    "explanation": {"en": f"{glyph} ({iast}) means {gloss}."},
                },
                ["words", "listen"],
            )
        )
    exercises.append(
        exercise(
            "ex-word-match",
            "match_pairs",
            {
                "prompt": {"en": "Match each word to its meaning.", "sa": None},
                "pairs": [
                    {"left": glyph, "left_iast": iast, "right": gloss, "audio_key": key}
                    for glyph, iast, gloss, key, _slugs in words[:4]
                ],
                "explanation": {"en": "These are ordinary words you can already sound out."},
            },
            ["words", "match"],
        )
    )
    exercises.append(
        exercise(
            "ex-word-en",
            "translate_sa_en",
            {
                "prompt": {"en": "What does this word mean?", "sa": "कमल"},
                "audio_key": "word_kamala",
                "input": "type",
                "expected_script": "en",
                "accepted_answers": ["lotus"],
                "explanation": {"en": "कमल (kamala) means lotus."},
            },
            ["words"],
        )
    )
    exercises.append(
        exercise(
            "ex-word-type",
            "listen_type",
            {
                "prompt": {"en": "Type the word you hear.", "sa": None},
                "audio_key": "word_guru",
                "input": "type",
                "expected_script": "either",
                "accepted_answers": ["गुरु"],
                "accepted_iast": ["guru"],
                "explanation": {"en": "गुरु (guru) means teacher."},
            },
            ["words", "listen", "listen_type"],
        )
    )
    exercises.append(
        exercise(
            "ex-word-asti",
            "multiple_choice",
            {
                "prompt": {"en": "अस्ति is a small verb you will use constantly. What does it mean?", "sa": "अस्ति"},
                "audio_key": audio("word_asti", "अस्ति", "word"),
                "script_units": ["vowel-a", "cons-sa", "cons-ta", "matra-i"],
                "options": [opt("a", "is"), opt("b", "goes"), opt("c", "book")],
                "correct_option_id": "a",
                "explanation": {"en": "अस्ति (asti) means is, or there is."},
            },
            ["words"],
        )
    )
    return {
        "slug": "sk-first-words",
        "title": "First words",
        "sort_order": 9,
        "color": "#1F6F5B",
        "icon_key": "words",
        "is_published": True,
        "lessons": [
            {
                "slug": "ls-first-words",
                "title": "Names and things",
                "sort_order": 1,
                "lesson_kind": "teach",
                "heart_mode": "infinite",
                "lexemes": ["lx-rama", "lx-sita", "lx-kamala", "lx-guru", "lx-asti"],
                "exercises": exercises,
            }
        ],
    }


def _sentence_skill():
    audio("sent_rama_asti", "रामः अस्ति", "sentence")
    audio("sent_sita_asti", "सीता अस्ति", "sentence")
    audio("sent_tat_pustakam", "तत् पुस्तकम्", "sentence")
    audio("sent_phalam_atra", "फलम् अत्र अस्ति", "sentence")
    audio("sent_jalam_tatra", "जलम् तत्र नास्ति", "sentence")
    audio("sent_mama_nama", "मम नाम रामः", "sentence")
    audio("word_dhanyavadah", "धन्यवादः", "word")
    audio("word_namaste", "नमस्ते", "word")
    exercises = [
        exercise(
            "ex-sent-rama",
            "word_bank",
            {
                "prompt": {"en": "Build: Rāma is.", "sa": None},
                "audio_key": "sent_rama_asti",
                "script_units": ["cons-ra", "matra-aa", "cons-ma", "mark-visarga"],
                "tiles": ["रामः", "अस्ति", "फलम्", "गच्छति"],
                "accepted_sequences": [["रामः", "अस्ति"]],
                "explanation": {"en": "रामः अस्ति — Rāma is. रामः names him; अस्ति means is."},
            },
            ["sentences", "conversation"],
        ),
        exercise(
            "ex-sent-sita",
            "word_bank",
            {
                "prompt": {"en": "Build: Sītā is.", "sa": None},
                "audio_key": "sent_sita_asti",
                "tiles": ["सीता", "अस्ति", "जलम्", "नमस्ते"],
                "accepted_sequences": [["सीता", "अस्ति"]],
                "explanation": {"en": "सीता अस्ति — Sītā is."},
            },
            ["sentences"],
        ),
        exercise(
            "ex-sent-book",
            "fill_blank",
            {
                "prompt": {"en": "Fill the missing word: That is a book.", "sa": None},
                "blank_sentence_sa": "तत् _____ ।",
                "audio_key": "sent_tat_pustakam",
                "input": "bank",
                "tiles": ["पुस्तकम्", "जलम्", "गच्छति"],
                "accepted_answers": ["पुस्तकम्"],
                "accepted_iast": ["pustakam"],
                "explanation": {"en": "पुस्तकम् (pustakam) means book. तत् पुस्तकम् — that is a book."},
            },
            ["sentences"],
        ),
        exercise(
            "ex-sent-fruit",
            "word_bank",
            {
                "prompt": {"en": "Build: A fruit is here.", "sa": None},
                "audio_key": "sent_phalam_atra",
                "tiles": ["फलम्", "अत्र", "अस्ति", "तत्र", "नास्ति"],
                "accepted_sequences": [["फलम्", "अत्र", "अस्ति"]],
                "explanation": {"en": "फलम् अत्र अस्ति — a fruit is here. अत्र means here."},
            },
            ["sentences"],
        ),
        exercise(
            "ex-sent-water",
            "listen_choice",
            {
                "prompt": {"en": "Listen. Where is the water not?", "sa": "जलम् तत्र नास्ति"},
                "audio_key": "sent_jalam_tatra",
                "options": [opt("a", "there"), opt("b", "here"), opt("c", "everywhere")],
                "correct_option_id": "a",
                "explanation": {"en": "जलम् तत्र नास्ति — water is not there. तत्र means there, and नास्ति means is not."},
            },
            ["sentences", "listen"],
        ),
        exercise(
            "ex-sent-name",
            "translate_en_sa",
            {
                "prompt": {"en": "Build or type: My name is Rāma.", "sa": None},
                "audio_key": "sent_mama_nama",
                "input": "type",
                "expected_script": "either",
                "accepted_answers": ["मम नाम रामः"],
                "accepted_iast": ["mama nāma rāmaḥ", "mama nama ramaḥ"],
                "explanation": {"en": "मम नाम रामः — my name is Rāma. You can later put your own name in that frame."},
            },
            ["sentences", "conversation"],
        ),
        exercise(
            "ex-sent-thanks",
            "translate_sa_en",
            {
                "prompt": {"en": "What does this line mean?", "sa": "धन्यवादः"},
                "audio_key": "word_dhanyavadah",
                "input": "type",
                "expected_script": "en",
                "accepted_answers": ["thank you", "thanks"],
                "explanation": {"en": "धन्यवादः (dhanyavādaḥ) is a polite thank you."},
            },
            ["sentences"],
        ),
        exercise(
            "ex-sent-greet",
            "multiple_choice",
            {
                "prompt": {"en": "Someone bows and says नमस्ते. What is a careful English gloss?", "sa": "नमस्ते"},
                "audio_key": "word_namaste",
                "options": [opt("a", "a respectful greeting"), opt("b", "goodbye forever"), opt("c", "a fruit")],
                "correct_option_id": "a",
                "explanation": {"en": "नमस्ते is a respectful greeting, not a casual throwaway hello and not goodbye."},
            },
            ["sentences", "conversation"],
        ),
    ]
    return {
        "slug": "sk-first-sentences",
        "title": "Your first sentences",
        "sort_order": 10,
        "color": "#E07A3D",
        "icon_key": "sentences",
        "is_published": True,
        "lessons": [
            {
                "slug": "ls-first-sentences",
                "title": "Short lines",
                "sort_order": 1,
                "lesson_kind": "teach",
                "heart_mode": "infinite",
                "lexemes": ["lx-rama", "lx-sita", "lx-asti", "lx-phalam", "lx-atra", "lx-jalam", "lx-tatra", "lx-nasti", "lx-pustakam", "lx-namaste", "lx-dhanyavadah"],
                "exercises": exercises,
            }
        ],
    }


ROADMAP = [
    ("unit-script-vowels", "The vowels", False, "Hear, read, and trace the independent vowels, then use them in a short greeting."),
    ("unit-script-consonants", "The consonants and first words", False, "Read the consonant rows and a few first sentences."),
    ("unit-conjuncts-and-sounds", "Conjuncts, syllables, and digits", True, "Read common joins such as क्ष and the digits ०–९."),
    ("unit-names-greetings", "Names and greetings", True, "Say your name and answer a polite greeting."),
    ("unit-this-and-that", "This and that", True, "Point to someone or something with this and that."),
    ("unit-things-around-us", "Things around us", True, "Say that a thing is here, or that it is not."),
    ("unit-doing-words", "Doing words", True, "Talk about going, reading, and simple actions."),
    ("unit-numbers", "Numbers and how many", True, "Count and ask how many."),
    ("unit-nouns-a-stems", "Nouns I: gender and a-stems", True, "Put a name and an object in a short sentence."),
    ("unit-plurals", "More than one", True, "Speak about more than one person or thing."),
    ("unit-pronouns", "I, you, this, who", True, "Use the everyday pronouns."),
    ("unit-cases", "Where things are", True, "Add a simple of, in, or from to a sentence you know."),
    ("unit-questions", "Questions and time", True, "Ask where, when, and how."),
    ("unit-family", "Family, work, and the day", True, "Talk about the people and hours of a day."),
    ("unit-feminine", "Feminine stems and adjectives", True, "Match a describing word to a feminine noun."),
    ("unit-sandhi", "Sandhi you can hear", True, "Hear two words blend, then see the join."),
    ("unit-verbs-ii", "Verbs II", True, "Meet a few more everyday verbs."),
    ("unit-past", "Talking about the past", True, "Say what was, in a short line."),
    ("unit-future", "Talking about the future", True, "Say what will be."),
    ("unit-manner", "Color and manner", True, "Add quickly, slowly, and a few opposites."),
    ("unit-gerunds", "Having done, and in order to", True, "Link two actions in one line."),
    ("unit-longer", "Longer sentences", True, "Join ideas with when, if, and although."),
    ("unit-compounds", "Word-joining", True, "Notice when two familiar words have been joined."),
    ("unit-reading", "A first classical reading", True, "Read one short traditional line, word by word."),
]


LEXEMES = [
    ("lx-a", "अ", "a", "letter", None, "vowel_a", "the short vowel a"),
    ("lx-aa", "आ", "ā", "letter", None, "vowel_aa", "the long vowel ā"),
    ("lx-i", "इ", "i", "letter", None, "vowel_i", "the short vowel i"),
    ("lx-ii", "ई", "ī", "letter", None, "vowel_ii", "the long vowel ī"),
    ("lx-u", "उ", "u", "letter", None, "vowel_u", "the short vowel u"),
    ("lx-uu", "ऊ", "ū", "letter", None, "vowel_uu", "the long vowel ū"),
    ("lx-e", "ए", "e", "letter", None, "vowel_e", "the vowel e"),
    ("lx-o", "ओ", "o", "letter", None, "vowel_o", "the vowel o"),
    ("lx-ka", "क", "ka", "letter", None, "cons_ka", "the consonant ka"),
    ("lx-ca", "च", "ca", "letter", None, "cons_ca", "the consonant ca"),
    ("lx-tta", "ट", "ṭa", "letter", None, "cons_tta", "the consonant ṭa"),
    ("lx-ta", "त", "ta", "letter", None, "cons_ta", "the consonant ta"),
    ("lx-pa", "प", "pa", "letter", None, "cons_pa", "the consonant pa"),
    ("lx-rama", "राम", "rāma", "noun", "m", "word_rama", "Rāma, a traditional name"),
    ("lx-sita", "सीता", "sītā", "noun", "f", "word_sita", "Sītā, a traditional name"),
    ("lx-kamala", "कमल", "kamala", "noun", "n", "word_kamala", "lotus"),
    ("lx-guru", "गुरु", "guru", "noun", "m", "word_guru", "teacher"),
    ("lx-phala", "फल", "phala", "noun", "n", "word_phala", "fruit"),
    ("lx-phalam", "फलम्", "phalam", "noun", "n", "word_phalam", "a fruit"),
    ("lx-jala", "जल", "jala", "noun", "n", "word_jala", "water"),
    ("lx-jalam", "जलम्", "jalam", "noun", "n", "word_jalam", "water"),
    ("lx-nara", "नर", "nara", "noun", "m", "word_nara", "man"),
    ("lx-vana", "वन", "vana", "noun", "n", "word_vana", "forest"),
    ("lx-grham", "गृहम्", "gṛham", "noun", "n", "word_grham", "house"),
    ("lx-pustakam", "पुस्तकम्", "pustakam", "noun", "n", "word_pustakam", "book"),
    ("lx-namaste", "नमस्ते", "namaste", "phrase", None, "word_namaste", "a respectful greeting"),
    ("lx-dhanyavadah", "धन्यवादः", "dhanyavādaḥ", "phrase", None, "word_dhanyavadah", "thank you"),
    ("lx-asti", "अस्ति", "asti", "verb", None, "word_asti", "is; there is"),
    ("lx-nasti", "नास्ति", "nāsti", "verb", None, "word_nasti", "is not; there is not"),
    ("lx-gacchati", "गच्छति", "gacchati", "verb", None, "word_gacchati", "goes"),
    ("lx-pathati", "पठति", "paṭhati", "verb", None, "word_pathati", "reads; studies"),
    ("lx-aham", "अहम्", "aham", "pronoun", None, "word_aham", "I"),
    ("lx-bhavan", "भवान्", "bhavān", "pronoun", "m", "word_bhavan", "you (polite)"),
    ("lx-atra", "अत्र", "atra", "adverb", None, "word_atra", "here"),
    ("lx-tatra", "तत्र", "tatra", "adverb", None, "word_tatra", "there"),
]

ACHIEVEMENTS = [
    ("first-lesson", "First steps", "Finish your first lesson.", 10, 1, {"type": "lessons_completed", "count": 1}),
    ("first-sentence", "A first sentence", "Finish the first-sentences skill.", 15, 2, {"type": "skill_complete", "skill_slug": "sk-first-sentences"}),
    ("script-starter", "Script starter", "Finish the vowels unit.", 20, 2, {"type": "unit_complete", "unit_slug": "unit-script-vowels"}),
    ("script-adept", "Script adept", "Finish the consonants unit.", 25, 3, {"type": "unit_complete", "unit_slug": "unit-script-consonants"}),
    ("streak-3", "Three mornings", "Meet your goal three days in a row.", 15, 2, {"type": "streak", "days": 3}),
    ("streak-7", "A week of practice", "Meet your goal seven days in a row.", 30, 4, {"type": "streak", "days": 7}),
    ("xp-100", "One hundred", "Earn 100 XP.", 10, 1, {"type": "lifetime_xp", "xp": 100}),
    ("words-10", "Ten words", "Review ten words at least once.", 15, 2, {"type": "words_reviewed", "count": 10}),
    ("perfect-lesson", "Clean lesson", "Finish a lesson with no mistakes.", 10, 1, {"type": "perfect_lesson"}),
    ("letters-10", "Ten letters", "Master ten script signs, so their sounds can fade.", 15, 2, {"type": "letters_mastered", "count": 10}),
    ("script-reader", "Script reader", "Master the vowels and consonants that gate reading.", 40, 5, {"type": "script_reader"}),
]

LEAGUES = [
    ("seed", "Seed", 1, 0),
    ("sprout", "Sprout", 2, 50),
    ("lotus", "Lotus", 3, 150),
    ("sandalwood", "Sandalwood", 4, 300),
    ("himalaya", "Himalaya", 5, 600),
]


# A vowel sign or mark on its own has no base letter, and Indic-Speak can
# return several seconds of noise for it. Speak these on the carrier क.
SPOKEN_WITH_CARRIER = {
    "matra_aa": "का",
    "matra_i": "कि",
    "matra_u": "कु",
    "matra_o": "को",
    "matra_au": "कौ",
    "mark_anusvara": "कं",
    "mark_candrabindu": "कँ",
    "mark_virama": "क्",
}


def main() -> None:
    for row in SCRIPT_UNITS:
        audio(row["audio_key"], SPOKEN_WITH_CARRIER.get(row["audio_key"], row["glyph"]), row["kind"])
    for _slug, lemma, _iast, _pos, _gender, key, _gloss in LEXEMES:
        audio(key, lemma, "lexeme")
    units = build_units()
    _dump_yaml(
        CONTENT / "courses" / "sa-en" / "course.yaml",
        {
            "slug": "sa-en",
            "target_lang": "sa",
            "instruction_lang": "en",
            "title": "Sanskrit",
            "description": "Learn to read, write, and understand Sanskrit through English. Start with the Devanagari letters, then everyday words, first sentences, and step up to richer grammar — short lessons, every day.",
            "is_published": True,
            "sort_order": 1,
            "roadmap": [
                {"slug": slug, "title": title, **({"status": "coming_soon", "description": description} if soon else {"description": description})}
                for slug, title, soon, description in ROADMAP
            ],
        },
    )
    _dump_yaml(CONTENT / "courses" / "sa-en" / "units" / "01-script-vowels.yaml", units[0])
    _dump_yaml(CONTENT / "courses" / "sa-en" / "units" / "02-script-consonants.yaml", units[1])
    _dump_yaml(
        CONTENT / "courses" / "sa-en" / "lexemes.yaml",
        {
            "lexemes": [
                {
                    "slug": slug,
                    "lemma": lemma,
                    "lemma_latin": iast,
                    "pos": pos,
                    "gender": gender,
                    "audio_key": key,
                    "gloss": gloss,
                    "tags": ["letter"] if pos == "letter" else ["core"],
                }
                for slug, lemma, iast, pos, gender, key, gloss in LEXEMES
            ]
        },
    )
    _dump_yaml(CONTENT / "courses" / "sa-en" / "audio_keys.yaml", {"keys": list(AUDIO.values())})
    _dump_yaml(
        CONTENT / "catalog" / "script_units.yaml",
        {"script_units": [{key: value for key, value in row.items() if key != "stem"} for row in SCRIPT_UNITS]},
    )
    _dump_yaml(
        CONTENT / "catalog" / "achievements.yaml",
        {
            "achievements": [
                {"slug": slug, "title": title, "description": description, "xp_reward": xp, "gem_reward": gems, "rule": rule, "icon_key": slug}
                for slug, title, description, xp, gems, rule in ACHIEVEMENTS
            ]
        },
    )
    _dump_yaml(
        CONTENT / "catalog" / "leagues.yaml",
        {"leagues": [{"slug": slug, "title": title, "sort_order": order, "min_xp": xp} for slug, title, order, xp in LEAGUES]},
    )
    _dump_yaml(
        CONTENT / "catalog" / "languages.yaml",
        {
            "languages": [
                {"code": "sa", "name_en": "Sanskrit", "native_name": "संस्कृतम्", "script": "Deva", "is_target": True, "is_instruction": False},
                {"code": "en", "name_en": "English", "native_name": "English", "script": "Latn", "is_target": False, "is_instruction": True},
                {"code": "hi", "name_en": "Hindi", "native_name": "हिन्दी", "script": "Deva", "is_target": True, "is_instruction": True},
            ]
        },
    )
    _write_seed()
    print(f"audio keys: {len(AUDIO)}")
    print("unit files written")


def _dump_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False, width=100)


def _sql(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def _write_seed() -> None:
    lines = [
        "-- Languages, script catalog, achievements, and league names.",
        "-- Lesson content is loaded by content/import.py.",
        "insert into public.languages (code, name_en, native_name, script, is_target, is_instruction)",
        "values",
        "  ('sa', 'Sanskrit', 'संस्कृतम्', 'Deva', true, false),",
        "  ('en', 'English', 'English', 'Latn', false, true),",
        "  ('hi', 'Hindi', 'हिन्दी', 'Deva', true, true)",
        "on conflict (code) do nothing;",
        "",
    ]
    columns = [
        "language_code",
        "slug",
        "glyph",
        "iast",
        "kind",
        "sort_order",
        "is_mastery_gate",
        "audio_key",
        "approx_en",
        "articulation",
        "length_class",
        "aspiration",
        "voicing",
        "contrast_note",
    ]
    values = []
    for row in SCRIPT_UNITS:
        values.append("(" + ", ".join(_sql(row.get(column)) for column in columns) + ")")
    lines.append("insert into public.script_units (" + ", ".join(columns) + ")")
    lines.append("values")
    lines.append(",\n".join(values))
    lines.append("on conflict (language_code, slug) do update set")
    lines.append("  glyph = excluded.glyph,")
    lines.append("  iast = excluded.iast,")
    lines.append("  approx_en = excluded.approx_en,")
    lines.append("  articulation = excluded.articulation,")
    lines.append("  length_class = excluded.length_class,")
    lines.append("  aspiration = excluded.aspiration,")
    lines.append("  voicing = excluded.voicing,")
    lines.append("  contrast_note = excluded.contrast_note,")
    lines.append("  audio_key = excluded.audio_key,")
    lines.append("  is_mastery_gate = excluded.is_mastery_gate;")
    lines.append("")
    lines.append("insert into public.achievements (slug, title, description, icon_key, xp_reward, gem_reward, rule)")
    lines.append("values")
    achievement_rows = []
    for slug, title, description, xp, gems, rule in ACHIEVEMENTS:
        rule_sql = _sql(json.dumps(rule, ensure_ascii=False)) + "::jsonb"
        achievement_rows.append(
            f"({_sql(slug)}, {_sql(title)}, {_sql(description)}, {_sql(slug)}, {xp}, {gems}, {rule_sql})"
        )
    lines.append(",\n".join(achievement_rows))
    lines.append("on conflict (slug) do update set title = excluded.title, description = excluded.description, rule = excluded.rule, xp_reward = excluded.xp_reward, gem_reward = excluded.gem_reward;")
    lines.append("")
    lines.append("insert into public.leagues (slug, title, sort_order, min_xp) values")
    lines.append(",\n".join(f"({_sql(slug)}, {_sql(title)}, {order}, {xp})" for slug, title, order, xp in LEAGUES))
    lines.append("on conflict (slug) do update set title = excluded.title, sort_order = excluded.sort_order, min_xp = excluded.min_xp;")
    lines.append("")
    path = ROOT / "supabase" / "seed.sql"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
