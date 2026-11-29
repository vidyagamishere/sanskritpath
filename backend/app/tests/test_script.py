from app.data.phonetics import BY_SLUG
from app.services.script import annotate_words, segment_aksharas, word_iast


def _slugs(text: str) -> list[str]:
    found: list[str] = []
    for part in segment_aksharas(text):
        found.extend(part["unit_slugs"])
    return found


def test_independent_vowel():
    parts = segment_aksharas("अ")
    assert parts == [{"akshara": "अ", "unit_slugs": ["vowel-a"], "iast": "a"}]


def test_ka_matras_and_virama():
    assert word_iast("का") == "kā"
    assert word_iast("कि") == "ki"
    assert word_iast("की") == "kī"
    assert word_iast("कु") == "ku"
    assert word_iast("कृ") == "kṛ"
    assert word_iast("क्") == "k"
    assert "mark-virama" in _slugs("क्")
    assert word_iast("कं") == "kaṃ"
    assert word_iast("कः") == "kaḥ"


def test_conjuncts_and_showcase_words():
    assert word_iast("क्ष") == "kṣa"
    assert "conj-ksha" in _slugs("क्ष")
    assert word_iast("प्रज्ञा") == "prajñā"
    assert word_iast("कृष्ण") == "kṛṣṇa"
    assert word_iast("सत्यम्") == "satyam"
    assert word_iast("अहिंसा") == "ahiṃsā"
    assert word_iast("क्षत्रिय") == "kṣatriya"
    assert word_iast("रामः") == "rāmaḥ"
    assert word_iast("गच्छति") == "gacchati"


def test_mixed_mastery_sentence_and_override():
    gates = {row["slug"]: row["is_mastery_gate"] for row in BY_SLUG.values()}
    rama = set(_slugs("रामः"))
    words = annotate_words("रामः गच्छति", rama, gates)
    lexical = [word for word in words if word["is_word"]]
    assert lexical[0]["show_iast"] is False
    assert lexical[1]["show_iast"] is True
    assert lexical[1]["iast"] == "gacchati"
    forced = annotate_words("रामः", rama, gates, always_show_iast=True)
    assert forced[0]["show_iast"] is True


def test_rare_vowel_does_not_block_when_others_are_mastered():
    gates = {slug: row["is_mastery_gate"] for slug, row in BY_SLUG.items()}
    # का plus a rare vowel in a following word.
    mastered = set(_slugs("का"))
    words = annotate_words("का", mastered, gates)
    assert words[0]["show_iast"] is False
    rare = annotate_words("ॠ", set(), gates)
    assert rare[0]["show_iast"] is True
