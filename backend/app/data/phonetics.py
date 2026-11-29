"""Sanskrit script catalog: glyphs, IAST, and pronunciation guides.

Articulation uses the five learner-facing names requested for the product:
guttural, palatal, cerebral (retroflex), dental, and labial.
"""

from __future__ import annotations


def _u(**kwargs: object) -> dict:
    row: dict = {
        "language_code": "sa",
        "is_mastery_gate": True,
        "audio_url": None,
        "approx_en": None,
        "articulation": None,
        "length_class": None,
        "aspiration": None,
        "voicing": None,
        "contrast_note": None,
        "stem": None,
    }
    row.update(kwargs)
    row.setdefault("audio_key", str(row["slug"]).replace("-", "_"))
    return row


_VOWELS = [
    _u(slug="vowel-a", glyph="अ", iast="a", stem="a", kind="vowel", approx_en="a as in alone", articulation="guttural", length_class="short", contrast_note="अ is short and relaxed. आ is the same sound held longer, as in father."),
    _u(slug="vowel-aa", glyph="आ", iast="ā", stem="ā", kind="vowel", approx_en="ā as in father", articulation="guttural", length_class="long", contrast_note="आ is long. Do not shorten it to the quick अ of alone."),
    _u(slug="vowel-i", glyph="इ", iast="i", stem="i", kind="vowel", approx_en="i as in pin", articulation="palatal", length_class="short", contrast_note="इ is short, as in pin. ई is the same sound held longer, as in machine."),
    _u(slug="vowel-ii", glyph="ई", iast="ī", stem="ī", kind="vowel", approx_en="ī as in machine", articulation="palatal", length_class="long", contrast_note="ई is long. इ is the short partner."),
    _u(slug="vowel-u", glyph="उ", iast="u", stem="u", kind="vowel", approx_en="u as in put", articulation="labial", length_class="short", contrast_note="उ is short, with rounded lips. ऊ holds that rounding longer."),
    _u(slug="vowel-uu", glyph="ऊ", iast="ū", stem="ū", kind="vowel", approx_en="ū as in rule", articulation="labial", length_class="long", contrast_note="ऊ is the long partner of उ."),
    _u(slug="vowel-r", glyph="ऋ", iast="ṛ", stem="ṛ", kind="vowel", approx_en="ṛ, a short vowel like ri in rig", articulation="cerebral", length_class="short", contrast_note="ऋ is a vowel, not the consonant र. The tongue tip lifts briefly."),
    _u(slug="vowel-rr", glyph="ॠ", iast="ṝ", stem="ṝ", kind="vowel", is_mastery_gate=False, approx_en="ṝ, the long form of ṛ", articulation="cerebral", length_class="long", contrast_note="ॠ is rare. You only need to recognize it."),
    _u(slug="vowel-l", glyph="ऌ", iast="ḷ", stem="ḷ", kind="vowel", is_mastery_gate=False, approx_en="ḷ, a rare vowel like li", articulation="dental", length_class="short", contrast_note="ऌ is rare. Recognize it; it does not block reading practice."),
    _u(slug="vowel-ll", glyph="ॡ", iast="ḹ", stem="ḹ", kind="vowel", is_mastery_gate=False, approx_en="ḹ, the long form of ḷ", articulation="dental", length_class="long", contrast_note="ॡ is very rare. Recognition is enough."),
    _u(slug="vowel-e", glyph="ए", iast="e", stem="e", kind="vowel", approx_en="e as in they", articulation="palatal", length_class="long", contrast_note="ए is a long e. ऐ glides, like the vowel in aisle."),
    _u(slug="vowel-ai", glyph="ऐ", iast="ai", stem="ai", kind="vowel", approx_en="ai as in aisle", articulation="palatal", length_class="long", contrast_note="ऐ is a glide. ए is a steady e, as in they."),
    _u(slug="vowel-o", glyph="ओ", iast="o", stem="o", kind="vowel", approx_en="o as in go", articulation="labial", length_class="long", contrast_note="ओ is a steady o. औ glides, as in cow."),
    _u(slug="vowel-au", glyph="औ", iast="au", stem="au", kind="vowel", approx_en="au as in cow", articulation="labial", length_class="long", contrast_note="औ is a glide. ओ is the steady o of go."),
]

_MARKS = [
    _u(slug="mark-anusvara", glyph="ं", iast="ṃ", stem="ṃ", kind="mark", approx_en="a nasal hum; the exact n or m follows the next sound", articulation="nasal", contrast_note="ं borrows the nasal of the following consonant. Before a pause it is a simple hum."),
    _u(slug="mark-visarga", glyph="ः", iast="ḥ", stem="ḥ", kind="mark", approx_en="a soft echo of h after the vowel", articulation="guttural", contrast_note="ः is a light breath after the vowel, as at the end of नमः."),
    _u(slug="mark-candrabindu", glyph="ँ", iast="m̐", stem="m̐", kind="mark", approx_en="a light nasal color on the vowel", articulation="nasal", contrast_note="ँ nasalizes the vowel itself. ं is a separate nasal consonant sound."),
    _u(slug="mark-virama", glyph="्", iast="∅", stem="", kind="mark", approx_en="no vowel; the consonant stops short", articulation="mark", contrast_note="् cancels the short a that a consonant letter otherwise carries. क is ka; क् is k."),
]

_MATRAS = [
    _u(slug="matra-aa", glyph="ा", iast="ā", stem="ā", kind="matra", approx_en="ā as in father, written after the consonant", articulation="guttural", length_class="long", contrast_note="ा lengthens the inherent a. का is kā, not ka."),
    _u(slug="matra-i", glyph="ि", iast="i", stem="i", kind="matra", approx_en="i as in pin, written before the consonant", articulation="palatal", length_class="short", contrast_note="ि is short i. The sign sits before the consonant, but you say it after."),
    _u(slug="matra-ii", glyph="ी", iast="ī", stem="ī", kind="matra", approx_en="ī as in machine", articulation="palatal", length_class="long", contrast_note="ी is the long partner of ि."),
    _u(slug="matra-u", glyph="ु", iast="u", stem="u", kind="matra", approx_en="u as in put, written under the consonant", articulation="labial", length_class="short", contrast_note="ु is short u. ू is the same sound held longer."),
    _u(slug="matra-uu", glyph="ू", iast="ū", stem="ū", kind="matra", approx_en="ū as in rule", articulation="labial", length_class="long", contrast_note="ू is long u."),
    _u(slug="matra-r", glyph="ृ", iast="ṛ", stem="ṛ", kind="matra", approx_en="ṛ, the vowel ri under the consonant", articulation="cerebral", length_class="short", contrast_note="ृ is the vowel ऋ attached to a consonant. कृ is kṛ."),
    _u(slug="matra-rr", glyph="ॄ", iast="ṝ", stem="ṝ", kind="matra", is_mastery_gate=False, approx_en="ṝ, the long vocalic r", articulation="cerebral", length_class="long", contrast_note="ॄ is rare. Recognize it."),
    _u(slug="matra-l", glyph="ॢ", iast="ḷ", stem="ḷ", kind="matra", is_mastery_gate=False, approx_en="ḷ, the rare vocalic l", articulation="dental", length_class="short", contrast_note="ॢ is rare. Recognize it."),
    _u(slug="matra-e", glyph="े", iast="e", stem="e", kind="matra", approx_en="e as in they", articulation="palatal", length_class="long", contrast_note="े is a steady e. ै glides."),
    _u(slug="matra-ai", glyph="ै", iast="ai", stem="ai", kind="matra", approx_en="ai as in aisle", articulation="palatal", length_class="long", contrast_note="ै is the glide. े is the steady e."),
    _u(slug="matra-o", glyph="ो", iast="o", stem="o", kind="matra", approx_en="o as in go", articulation="labial", length_class="long", contrast_note="ो is a steady o. ौ glides, as in cow."),
    _u(slug="matra-au", glyph="ौ", iast="au", stem="au", kind="matra", approx_en="au as in cow", articulation="labial", length_class="long", contrast_note="ौ is the glide. ो is the steady o."),
]

_CONSONANTS = [
    _u(slug="cons-ka", glyph="क", iast="ka", stem="k", kind="consonant", approx_en="k as in skin, with a short a", articulation="guttural", aspiration="unaspirated", voicing="voiceless", contrast_note="क has no puff of air. ख adds a clear puff. English k in kite is closer to ख."),
    _u(slug="cons-kha", glyph="ख", iast="kha", stem="kh", kind="consonant", approx_en="kh, a k with a puff of air", articulation="guttural", aspiration="aspirated", voicing="voiceless", contrast_note="ख is क plus a puff of breath. Hold a hand in front of your mouth and feel it."),
    _u(slug="cons-ga", glyph="ग", iast="ga", stem="g", kind="consonant", approx_en="g as in go, with a short a", articulation="guttural", aspiration="unaspirated", voicing="voiced", contrast_note="ग is voiced, like g in go. घ adds a puff of air to that voiced g."),
    _u(slug="cons-gha", glyph="घ", iast="gha", stem="gh", kind="consonant", approx_en="gh, a voiced g with a puff of air", articulation="guttural", aspiration="aspirated", voicing="voiced", contrast_note="घ is the aspirated partner of ग."),
    _u(slug="cons-nga", glyph="ङ", iast="ṅa", stem="ṅ", kind="consonant", is_mastery_gate=False, approx_en="ng as in sing, usually before k or g", articulation="guttural", aspiration="unaspirated", voicing="nasal", contrast_note="ङ is the nasal of the क row. You mostly meet it inside clusters. Recognition is enough for now."),
    _u(slug="cons-ca", glyph="च", iast="ca", stem="c", kind="consonant", approx_en="ch as in church, tighter and without a puff", articulation="palatal", aspiration="unaspirated", voicing="voiceless", contrast_note="च is unaspirated. छ is the same place with a puff of air."),
    _u(slug="cons-cha", glyph="छ", iast="cha", stem="ch", kind="consonant", approx_en="ch with a strong puff of air", articulation="palatal", aspiration="aspirated", voicing="voiceless", contrast_note="छ is the aspirated partner of च."),
    _u(slug="cons-ja", glyph="ज", iast="ja", stem="j", kind="consonant", approx_en="j as in jam", articulation="palatal", aspiration="unaspirated", voicing="voiced", contrast_note="ज is voiced. झ adds a puff."),
    _u(slug="cons-jha", glyph="झ", iast="jha", stem="jh", kind="consonant", approx_en="jh, a voiced j with a puff of air", articulation="palatal", aspiration="aspirated", voicing="voiced", contrast_note="झ is the aspirated partner of ज."),
    _u(slug="cons-nya", glyph="ञ", iast="ña", stem="ñ", kind="consonant", is_mastery_gate=False, approx_en="ny as in canyon", articulation="palatal", aspiration="unaspirated", voicing="nasal", contrast_note="ञ is the nasal of the च row. Recognition is enough for now."),
    _u(slug="cons-tta", glyph="ट", iast="ṭa", stem="ṭ", kind="consonant", approx_en="ṭ, a t with the tongue curled back", articulation="cerebral", aspiration="unaspirated", voicing="voiceless", contrast_note="ट curls the tongue back to the roof of the mouth. त touches the teeth. They are different letters."),
    _u(slug="cons-ttha", glyph="ठ", iast="ṭha", stem="ṭh", kind="consonant", approx_en="ṭh, a curled-back t with a puff of air", articulation="cerebral", aspiration="aspirated", voicing="voiceless", contrast_note="ठ is the aspirated partner of ट."),
    _u(slug="cons-dda", glyph="ड", iast="ḍa", stem="ḍ", kind="consonant", approx_en="ḍ, a curled-back d", articulation="cerebral", aspiration="unaspirated", voicing="voiced", contrast_note="ड is the voiced cerebral stop. ढ adds a puff."),
    _u(slug="cons-ddha", glyph="ढ", iast="ḍha", stem="ḍh", kind="consonant", approx_en="ḍh, a curled-back d with a puff of air", articulation="cerebral", aspiration="aspirated", voicing="voiced", contrast_note="ढ is the aspirated partner of ड."),
    _u(slug="cons-nna", glyph="ण", iast="ṇa", stem="ṇ", kind="consonant", approx_en="ṇ, an n with the tongue curled back", articulation="cerebral", aspiration="unaspirated", voicing="nasal", contrast_note="ण is cerebral. न is dental, with the tongue on the teeth."),
    _u(slug="cons-ta", glyph="त", iast="ta", stem="t", kind="consonant", approx_en="t with the tongue on the teeth, no puff", articulation="dental", aspiration="unaspirated", voicing="voiceless", contrast_note="त touches the teeth and has no puff. ट curls the tongue back. थ adds a puff to त."),
    _u(slug="cons-tha", glyph="थ", iast="tha", stem="th", kind="consonant", approx_en="th, a dental t with a puff of air (not English th)", articulation="dental", aspiration="aspirated", voicing="voiceless", contrast_note="थ is त plus a puff. It is not the th of think."),
    _u(slug="cons-da", glyph="द", iast="da", stem="d", kind="consonant", approx_en="d with the tongue on the teeth", articulation="dental", aspiration="unaspirated", voicing="voiced", contrast_note="द is a dental d. ध adds a puff of air."),
    _u(slug="cons-dha", glyph="ध", iast="dha", stem="dh", kind="consonant", approx_en="dh, a dental d with a puff of air", articulation="dental", aspiration="aspirated", voicing="voiced", contrast_note="ध is the aspirated partner of द."),
    _u(slug="cons-na", glyph="न", iast="na", stem="n", kind="consonant", approx_en="n with the tongue on the teeth", articulation="dental", aspiration="unaspirated", voicing="nasal", contrast_note="न is the dental nasal. ण is the curled-back nasal."),
    _u(slug="cons-pa", glyph="प", iast="pa", stem="p", kind="consonant", approx_en="p as in spin, with a short a", articulation="labial", aspiration="unaspirated", voicing="voiceless", contrast_note="प has no puff. फ adds one. फ is not the English f."),
    _u(slug="cons-pha", glyph="फ", iast="pha", stem="ph", kind="consonant", approx_en="ph, a p with a puff of air, not English f", articulation="labial", aspiration="aspirated", voicing="voiceless", contrast_note="फ is प plus a puff of breath."),
    _u(slug="cons-ba", glyph="ब", iast="ba", stem="b", kind="consonant", approx_en="b as in boy", articulation="labial", aspiration="unaspirated", voicing="voiced", contrast_note="ब is voiced. भ adds a puff."),
    _u(slug="cons-bha", glyph="भ", iast="bha", stem="bh", kind="consonant", approx_en="bh, a b with a puff of air", articulation="labial", aspiration="aspirated", voicing="voiced", contrast_note="भ is the aspirated partner of ब."),
    _u(slug="cons-ma", glyph="म", iast="ma", stem="m", kind="consonant", approx_en="m as in moon", articulation="labial", aspiration="unaspirated", voicing="nasal", contrast_note="म is the labial nasal, the m of नमः."),
    _u(slug="cons-ya", glyph="य", iast="ya", stem="y", kind="consonant", approx_en="y as in yes", articulation="palatal", aspiration="unaspirated", voicing="voiced", contrast_note="य glides, like y in yes."),
    _u(slug="cons-ra", glyph="र", iast="ra", stem="r", kind="consonant", approx_en="a tapped r", articulation="cerebral", aspiration="unaspirated", voicing="voiced", contrast_note="र is a quick tap. ऋ is a vowel; र is a consonant."),
    _u(slug="cons-la", glyph="ल", iast="la", stem="l", kind="consonant", approx_en="l as in let", articulation="dental", aspiration="unaspirated", voicing="voiced", contrast_note="ल touches the teeth, like a clear l."),
    _u(slug="cons-va", glyph="व", iast="va", stem="v", kind="consonant", approx_en="a soft v, between v and w", articulation="labial", aspiration="unaspirated", voicing="voiced", contrast_note="व is softer than English v. The lips come close, and the teeth barely touch."),
    _u(slug="cons-sha", glyph="श", iast="śa", stem="ś", kind="consonant", approx_en="sh as in ship, with the tongue forward", articulation="palatal", aspiration="unaspirated", voicing="voiceless", contrast_note="श is a forward sh. ष curls the tongue back. स is a plain s."),
    _u(slug="cons-ssa", glyph="ष", iast="ṣa", stem="ṣ", kind="consonant", approx_en="ṣ, an sh with the tongue curled back", articulation="cerebral", aspiration="unaspirated", voicing="voiceless", contrast_note="ष is cerebral. श is palatal. स is a dental s."),
    _u(slug="cons-sa", glyph="स", iast="sa", stem="s", kind="consonant", approx_en="s as in sun", articulation="dental", aspiration="unaspirated", voicing="voiceless", contrast_note="स is a sharp s. श and ष are both sh sounds, made in different places."),
    _u(slug="cons-ha", glyph="ह", iast="ha", stem="h", kind="consonant", approx_en="h as in home", articulation="guttural", aspiration="unaspirated", voicing="voiced", contrast_note="ह is a voiced breath from the throat. ः is only an echo after a vowel."),
]

_CONJUNCTS = [
    _u(slug="conj-ksha", glyph="क्ष", iast="kṣa", stem="kṣ", kind="conjunct", approx_en="kṣa, क joined to ष", articulation="conjunct", contrast_note="क्ष is क् plus ष. Say k and then the curled-back sh, as one beat."),
    _u(slug="conj-tra", glyph="त्र", iast="tra", stem="tr", kind="conjunct", approx_en="tra, त joined to र", articulation="conjunct", contrast_note="त्र is त् plus र."),
    _u(slug="conj-jna", glyph="ज्ञ", iast="jña", stem="jñ", kind="conjunct", approx_en="jña, ज joined to ञ", articulation="conjunct", contrast_note="ज्ञ is ज् plus ञ. A common reading is gya in later speech; the written join is ja plus ña."),
    _u(slug="conj-dva", glyph="द्व", iast="dva", stem="dv", kind="conjunct", approx_en="dva, द joined to व", articulation="conjunct", contrast_note="द्व is द् plus व."),
    _u(slug="conj-tva", glyph="त्व", iast="tva", stem="tv", kind="conjunct", approx_en="tva, त joined to व", articulation="conjunct", contrast_note="त्व is त् plus व."),
    _u(slug="conj-pra", glyph="प्र", iast="pra", stem="pr", kind="conjunct", approx_en="pra, प joined to र", articulation="conjunct", contrast_note="प्र is प् plus र."),
    _u(slug="conj-nda", glyph="न्द", iast="nda", stem="nd", kind="conjunct", approx_en="nda, न joined to द", articulation="conjunct", contrast_note="न्द is न् plus द."),
]

_DIGITS = [
    _u(slug=f"digit-{n}", glyph=glyph, iast=str(n), stem=str(n), kind="digit", approx_en=f"digit {n}", articulation="digit", is_mastery_gate=False)
    for n, glyph in enumerate("०१२३४५६७८९")
]

SCRIPT_UNITS: list[dict] = []
for _row in [*_VOWELS, *_MARKS, *_MATRAS, *_CONSONANTS, *_CONJUNCTS, *_DIGITS]:
    _row["sort_order"] = len(SCRIPT_UNITS) + 1
    SCRIPT_UNITS.append(_row)

BY_SLUG = {row["slug"]: row for row in SCRIPT_UNITS}
VOWEL_BY_GLYPH = {row["glyph"]: row for row in SCRIPT_UNITS if row["kind"] == "vowel"}
CONS_BY_GLYPH = {row["glyph"]: row for row in SCRIPT_UNITS if row["kind"] == "consonant"}
MATRA_BY_GLYPH = {row["glyph"]: row for row in SCRIPT_UNITS if row["kind"] == "matra"}
MARK_ANUSVARA = BY_SLUG["mark-anusvara"]
MARK_VISARGA = BY_SLUG["mark-visarga"]
MARK_CANDRA = BY_SLUG["mark-candrabindu"]
MARK_VIRAMA = BY_SLUG["mark-virama"]
CONJUNCT_BY_GLYPH = {row["glyph"]: row for row in SCRIPT_UNITS if row["kind"] == "conjunct"}
DIGIT_BY_GLYPH = {row["glyph"]: row for row in SCRIPT_UNITS if row["kind"] == "digit"}

# Conjuncts keyed by the virama-joined consonants, e.g. "क्ष".
CONJUNCT_SEQUENCES = {row["glyph"]: row for row in SCRIPT_UNITS if row["kind"] == "conjunct"}


def public_guide(row: dict) -> dict:
    """Fields the learner may see. No answer keys live here."""
    return {
        "slug": row["slug"],
        "glyph": row["glyph"],
        "iast": row["iast"],
        "kind": row["kind"],
        "audio_key": row.get("audio_key"),
        "audio_url": row.get("audio_url"),
        "approx_en": row.get("approx_en"),
        "articulation": row.get("articulation"),
        "length_class": row.get("length_class"),
        "aspiration": row.get("aspiration"),
        "voicing": row.get("voicing"),
        "contrast_note": row.get("contrast_note"),
        "is_mastery_gate": row.get("is_mastery_gate", True),
    }
