import re

from g2p_en import G2p
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

g2p = G2p()

_LATIN_WORD_RE = re.compile(r"^[A-Za-z]+$")

SCRIPT_TO_CODE = {
    "devanagari": "hi",
    "hindi": "hi",
    "bengali": "bn",
    "gurmukhi": "pa",
    "punjabi": "pa",
    "gujarati": "gu",
    "odia": "or",
    "oriya": "or",
    "tamil": "ta",
    "telugu": "te",
    "kannada": "kn",
    "malayalam": "ml",
    "marathi": "hi",
}

SUPPORTED_TARGETS = {
    "en",
    "hi",
    "ta",
    "te",
    "kn",
    "ml",
    "bn",
    "gu",
    "mr",
    "pa",
    "or",
}

TARGET_ALIASES = {
    "english": "en",
    "hindi": "hi",
    "marathi": "mr",
    "punjabi": "pa",
    "odia": "or",
    "oriya": "or",
    "gujarati": "gu",
    "bengali": "bn",
    "tamil": "ta",
    "telugu": "te",
    "kannada": "kn",
    "malayalam": "ml",
}

_DEVANAGARI_VOWELS = {
    "अ": "a",
    "आ": "aa",
    "इ": "i",
    "ई": "ii",
    "उ": "u",
    "ऊ": "uu",
    "ऋ": "ri",
    "ए": "e",
    "ऐ": "ai",
    "ओ": "o",
    "औ": "au",
}

_DEVANAGARI_CONSONANTS = {
    "क": "k",
    "ख": "kh",
    "ग": "g",
    "घ": "gh",
    "ङ": "ng",
    "च": "ch",
    "छ": "chh",
    "ज": "j",
    "झ": "jh",
    "ञ": "ny",
    "ट": "t",
    "ठ": "th",
    "ड": "d",
    "ढ": "dh",
    "ण": "n",
    "त": "t",
    "थ": "th",
    "द": "d",
    "ध": "dh",
    "न": "n",
    "प": "p",
    "फ": "ph",
    "ब": "b",
    "भ": "bh",
    "म": "m",
    "य": "y",
    "र": "r",
    "ल": "l",
    "व": "v",
    "श": "sh",
    "ष": "sh",
    "स": "s",
    "ह": "h",
    "ळ": "l",
}

_DEVANAGARI_MATRAS = {
    "ा": "aa",
    "ि": "i",
    "ी": "ii",
    "ु": "u",
    "ू": "uu",
    "ृ": "ri",
    "े": "e",
    "ै": "ai",
    "ो": "o",
    "ौ": "au",
}

_DEVANAGARI_SIGNS = {
    "ं": "n",
    "ँ": "n",
    "ः": "h",
    "़": "",
}

_DEVANAGARI_DIGITS = {
    "०": "0",
    "१": "1",
    "२": "2",
    "३": "3",
    "४": "4",
    "५": "5",
    "६": "6",
    "७": "7",
    "८": "8",
    "९": "9",
}

_GUJARATI_VOWELS = {
    "\u0A85": "a",
    "\u0A86": "aa",
    "\u0A87": "i",
    "\u0A88": "ii",
    "\u0A89": "u",
    "\u0A8A": "uu",
    "\u0A8B": "ri",
    "\u0A8F": "e",
    "\u0A90": "ai",
    "\u0A93": "o",
    "\u0A94": "au",
}

_GUJARATI_CONSONANTS = {
    "\u0A95": "k",
    "\u0A96": "kh",
    "\u0A97": "g",
    "\u0A98": "gh",
    "\u0A99": "ng",
    "\u0A9A": "ch",
    "\u0A9B": "chh",
    "\u0A9C": "j",
    "\u0A9D": "jh",
    "\u0A9E": "ny",
    "\u0A9F": "t",
    "\u0AA0": "th",
    "\u0AA1": "d",
    "\u0AA2": "dh",
    "\u0AA3": "n",
    "\u0AA4": "t",
    "\u0AA5": "th",
    "\u0AA6": "d",
    "\u0AA7": "dh",
    "\u0AA8": "n",
    "\u0AAA": "p",
    "\u0AAB": "ph",
    "\u0AAC": "b",
    "\u0AAD": "bh",
    "\u0AAE": "m",
    "\u0AAF": "y",
    "\u0AB0": "r",
    "\u0AB2": "l",
    "\u0AB5": "v",
    "\u0AB6": "sh",
    "\u0AB7": "sh",
    "\u0AB8": "s",
    "\u0AB9": "h",
    "\u0AB3": "l",
}

_GUJARATI_MATRAS = {
    "\u0ABE": "aa",
    "\u0ABF": "i",
    "\u0AC0": "ii",
    "\u0AC1": "u",
    "\u0AC2": "uu",
    "\u0AC3": "ri",
    "\u0AC7": "e",
    "\u0AC8": "ai",
    "\u0ACB": "o",
    "\u0ACC": "au",
}

_GUJARATI_SIGNS = {
    "\u0A82": "m",
    "\u0A81": "m",
    "\u0A83": "h",
    "\u0ABC": "",
}

_GUJARATI_DIGITS = {
    "\u0AE6": "0",
    "\u0AE7": "1",
    "\u0AE8": "2",
    "\u0AE9": "3",
    "\u0AEA": "4",
    "\u0AEB": "5",
    "\u0AEC": "6",
    "\u0AED": "7",
    "\u0AEE": "8",
    "\u0AEF": "9",
}

_COMMON_LATIN_OVERRIDES = {
    "metadata": "मेटाडेटा",
    "metadeta": "मेटाडेटा",
    "metudaly": "मेटाडेटा",
}

_COMMON_LATIN_GUJARATI_OVERRIDES = {
    "metadata": "\u0AAE\u0AC7\u0A9F\u0ABE\u0AA1\u0AC7\u0A9F\u0ABE",
    "metadeta": "\u0AAE\u0AC7\u0A9F\u0ABE\u0AA1\u0AC7\u0A9F\u0ABE",
    "gujarati": "\u0A97\u0AC1\u0A9C\u0AB0\u0ABE\u0AA4\u0AC0",
    "gujarat": "\u0A97\u0AC1\u0A9C\u0AB0\u0ABE\u0AA4",
    "ame": "\u0A85\u0AAE\u0AC7",
}

# Hand-picked Latin word overrides for cleaner transliteration of common words.
# Unicode escapes are used to avoid terminal encoding issues on Windows.
_COMMON_LATIN_OVERRIDES.update(
    {
        "white": "\u0935\u094d\u0939\u093e\u0907\u091f",    # व्हाइट
        "pink": "\u092a\u093f\u0902\u0915",                  # पिंक
        "black": "\u092c\u094d\u0932\u0948\u0915",           # ब्लैक
        "blue": "\u092c\u094d\u0932\u0942",                  # ब्लू
        "red": "\u0930\u0947\u0921",                         # रेड
        "green": "\u0917\u094d\u0930\u0940\u0928",           # ग्रीन
        "yellow": "\u092f\u0947\u0932\u094b",                # येलो
        "orange": "\u0911\u0930\u0947\u0902\u091c",          # ऑरेंज
        "purple": "\u092a\u0930\u094d\u092a\u0932",          # पर्पल
        "brown": "\u092c\u094d\u0930\u093e\u0909\u0928",     # ब्राउन
        "grey": "\u0917\u094d\u0930\u0947",                  # ग्रे
        "gray": "\u0917\u094d\u0930\u0947",                  # ग्रे
    }
)

_CONSONANT_MAP = {
    "P": "प",
    "B": "ब",
    "T": "ट",
    "D": "ड",
    "K": "क",
    "G": "ग",
    "L": "ल",
    "M": "म",
    "N": "न",
    "F": "फ",
    "V": "व",
    "S": "स",
    "Z": "ज",
    "SH": "श",
    "CH": "च",
    "JH": "झ",
    "R": "र",
    "Y": "य",
    "W": "व",
    "HH": "ह",
    "TH": "थ",
    "DH": "ध",
    "NG": "ङ",
}

_VOWEL_INDEPENDENT = {
    "AA": "आ",
    "AE": "ऐ",
    "AH": "अ",
    "AO": "ऑ",
    "EH": "ए",
    "ER": "अर",
    "EY": "ए",
    "IH": "इ",
    "IY": "ई",
    "OW": "ओ",
    "UH": "उ",
    "UW": "ऊ",
}

_VOWEL_MATRA = {
    "AA": "ा",
    "AE": "ै",
    "AH": "",
    "AO": "ॉ",
    "EH": "े",
    "ER": "र",
    "EY": "े",
    "IH": "ि",
    "IY": "ी",
    "OW": "ो",
    "UH": "ु",
    "UW": "ू",
}

_DEVANAGARI_VIRAMA = "\u094d"
_GUJARATI_VIRAMA = "\u0ACD"

_ROMAN_TO_GUJARATI_CONSONANTS = [
    ("chh", "\u0A9B"),
    ("ksh", "\u0A95\u0ACD\u0AB7"),
    ("kh", "\u0A96"),
    ("gh", "\u0A98"),
    ("jh", "\u0A9D"),
    ("th", "\u0AA5"),
    ("dh", "\u0AA7"),
    ("ph", "\u0AAB"),
    ("bh", "\u0AAD"),
    ("sh", "\u0AB6"),
    ("zh", "\u0A9D"),
    ("ch", "\u0A9A"),
    ("ng", "\u0A99"),
    ("ny", "\u0A9E"),
    ("k", "\u0A95"),
    ("g", "\u0A97"),
    ("j", "\u0A9C"),
    ("t", "\u0AA4"),
    ("d", "\u0AA6"),
    ("n", "\u0AA8"),
    ("p", "\u0AAA"),
    ("b", "\u0AAC"),
    ("m", "\u0AAE"),
    ("y", "\u0AAF"),
    ("r", "\u0AB0"),
    ("l", "\u0AB2"),
    ("v", "\u0AB5"),
    ("w", "\u0AB5"),
    ("s", "\u0AB8"),
    ("h", "\u0AB9"),
    ("f", "\u0AAB"),
    ("x", "\u0A95\u0ACD\u0AB8"),
]

_ROMAN_TO_GUJARATI_INDEPENDENT_VOWELS = {
    "aa": "\u0A86",
    "ai": "\u0A90",
    "au": "\u0A94",
    "ee": "\u0A88",
    "ii": "\u0A88",
    "oo": "\u0A8A",
    "uu": "\u0A8A",
    "a": "\u0A85",
    "i": "\u0A87",
    "u": "\u0A89",
    "e": "\u0A8F",
    "o": "\u0A93",
}

_ROMAN_TO_GUJARATI_MATRAS = {
    "aa": "\u0ABE",
    "ai": "\u0AC8",
    "au": "\u0ACC",
    "ee": "\u0AC0",
    "ii": "\u0AC0",
    "oo": "\u0AC2",
    "uu": "\u0AC2",
    "a": "",
    "i": "\u0ABF",
    "u": "\u0AC1",
    "e": "\u0AC7",
    "o": "\u0ACB",
}

_ROMAN_VOWEL_ORDER = ["aa", "ai", "au", "ee", "ii", "oo", "uu", "a", "i", "u", "e", "o"]


def _char_type(ch):
    if ch.isascii() and ch.isalpha():
        return "latin"
    if "\u0900" <= ch <= "\u097F":
        return "hi"
    if "\u0980" <= ch <= "\u09FF":
        return "bn"
    if "\u0A00" <= ch <= "\u0A7F":
        return "pa"
    if "\u0A80" <= ch <= "\u0AFF":
        return "gu"
    if "\u0B00" <= ch <= "\u0B7F":
        return "or"
    if "\u0B80" <= ch <= "\u0BFF":
        return "ta"
    if "\u0C00" <= ch <= "\u0C7F":
        return "te"
    if "\u0C80" <= ch <= "\u0CFF":
        return "kn"
    if "\u0D00" <= ch <= "\u0D7F":
        return "ml"
    return "other"


def _normalize_source_script(source_script):
    source = (source_script or "").strip().lower()

    if source in {"latin", "en", "english"}:
        return "latin"
    if source in {"mixed"}:
        return "mixed"
    if source in SCRIPT_TO_CODE:
        return SCRIPT_TO_CODE[source]

    raise ValueError(
        "Unsupported source script. Use Latin, Mixed, or an Indic script like Gujarati/Devanagari."
    )


def _normalize_target_lang(target_lang):
    target = (target_lang or "").strip().lower()
    target = TARGET_ALIASES.get(target, target)
    if target == "mr":
        # Marathi uses Devanagari script, so transliterate to Hindi script code.
        return "hi"
    return target


def _latin_word_to_devanagari(word):
    # Keep short uppercase acronyms as-is.
    if word.isupper() and len(word) <= 4:
        return word

    override = _COMMON_LATIN_OVERRIDES.get(word.lower())
    if override:
        return override

    phonemes = g2p(word)
    output = []
    has_pending_consonant = False

    for phoneme in phonemes:
        if phoneme == " ":
            continue

        base = re.sub(r"\d", "", phoneme)

        if base in _CONSONANT_MAP:
            if has_pending_consonant:
                output.append(_DEVANAGARI_VIRAMA)
            output.append(_CONSONANT_MAP[base])
            has_pending_consonant = True
            continue

        if base in _VOWEL_INDEPENDENT:
            if has_pending_consonant:
                matra = _VOWEL_MATRA.get(base, "")
                if matra:
                    output.append(matra)
            else:
                output.append(_VOWEL_INDEPENDENT[base])
            has_pending_consonant = False

    final_word = "".join(output).strip()
    return final_word if final_word else word


def _latin_text_to_devanagari(text):
    tokens = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
    output = []

    for token in tokens:
        if _LATIN_WORD_RE.fullmatch(token):
            output.append(_latin_word_to_devanagari(token))
        else:
            output.append(token)

    return "".join(output)


def _romanize_devanagari(text):
    output = []
    i = 0
    while i < len(text):
        ch = text[i]

        if ch in _DEVANAGARI_DIGITS:
            output.append(_DEVANAGARI_DIGITS[ch])
            i += 1
            continue

        if ch in _DEVANAGARI_VOWELS:
            output.append(_DEVANAGARI_VOWELS[ch])
            i += 1
            continue

        if ch in _DEVANAGARI_CONSONANTS:
            base = _DEVANAGARI_CONSONANTS[ch]
            next_char = text[i + 1] if i + 1 < len(text) else ""

            if next_char == "्":
                output.append(base)
                i += 2
                continue

            if next_char in _DEVANAGARI_MATRAS:
                output.append(base + _DEVANAGARI_MATRAS[next_char])
                i += 2
                continue

            output.append(base + "a")
            i += 1
            continue

        if ch in _DEVANAGARI_SIGNS:
            output.append(_DEVANAGARI_SIGNS[ch])
            i += 1
            continue

        output.append(ch)
        i += 1

    romanized = "".join(output)
    romanized = re.sub(r"\s+", " ", romanized).strip()
    return romanized


def _simplify_romanized(romanized_text):
    words = romanized_text.split(" ")
    simplified = []

    for word in words:
        w = word
        w = w.replace("aa", "a").replace("ii", "i").replace("uu", "u")
        if len(w) > 3 and w.endswith("a"):
            w = w[:-1]
        simplified.append(w)

    return " ".join(simplified).strip()


def _count_gujarati_syllables(text):
    count = 0
    for ch in text:
        if ch in _GUJARATI_VOWELS or ch in _GUJARATI_CONSONANTS:
            count += 1
    return count


def _simplify_gujarati_romanized(word):
    simplified = word
    simplified = simplified.replace("aa", "a")
    simplified = simplified.replace("ee", "i").replace("ii", "i")
    simplified = simplified.replace("oo", "u").replace("uu", "u")
    if len(simplified) > 3 and simplified.endswith("a"):
        simplified = simplified[:-1]
    return simplified


def _romanize_gujarati_word(word):
    output = []
    i = 0
    while i < len(word):
        ch = word[i]

        if ch in _GUJARATI_DIGITS:
            output.append(_GUJARATI_DIGITS[ch])
            i += 1
            continue

        if ch in _GUJARATI_VOWELS:
            output.append(_GUJARATI_VOWELS[ch])
            i += 1
            continue

        if ch in _GUJARATI_CONSONANTS:
            base = _GUJARATI_CONSONANTS[ch]
            next_char = word[i + 1] if i + 1 < len(word) else ""

            if next_char == _GUJARATI_VIRAMA:
                output.append(base)
                i += 2
                continue

            if next_char in _GUJARATI_MATRAS:
                output.append(base + _GUJARATI_MATRAS[next_char])
                i += 2
                continue

            output.append(base + "a")
            i += 1
            continue

        if ch in _GUJARATI_SIGNS:
            output.append(_GUJARATI_SIGNS[ch])
            i += 1
            continue

        output.append(ch)
        i += 1

    romanized = "".join(output)
    if _count_gujarati_syllables(word) > 1:
        romanized = _simplify_gujarati_romanized(romanized)
    return re.sub(r"\s+", " ", romanized).strip()


def _romanize_gujarati_text(text):
    tokens = re.findall(r"[\u0A80-\u0AFF]+|[^\u0A80-\u0AFF]+", text)
    output = []
    for token in tokens:
        if re.fullmatch(r"[\u0A80-\u0AFF]+", token):
            output.append(_romanize_gujarati_word(token))
        else:
            output.append(token)
    return "".join(output)


def _match_roman_consonant(text, index):
    remaining = text[index:].lower()
    for pattern, glyph in _ROMAN_TO_GUJARATI_CONSONANTS:
        if remaining.startswith(pattern):
            return pattern, glyph
    return "", ""


def _match_roman_vowel(text, index):
    remaining = text[index:].lower()
    for pattern in _ROMAN_VOWEL_ORDER:
        if remaining.startswith(pattern):
            return pattern
    return ""


def _latin_word_to_gujarati(word):
    if word.isupper() and len(word) <= 4:
        return word

    override = _COMMON_LATIN_GUJARATI_OVERRIDES.get(word.lower())
    if override:
        return override

    lower = word.lower()
    output = []
    i = 0

    while i < len(lower):
        vowel = _match_roman_vowel(lower, i)
        if vowel:
            output.append(_ROMAN_TO_GUJARATI_INDEPENDENT_VOWELS[vowel])
            i += len(vowel)
            continue

        consonant_key, consonant_glyph = _match_roman_consonant(lower, i)
        if consonant_key:
            output.append(consonant_glyph)
            i += len(consonant_key)

            vowel = _match_roman_vowel(lower, i)
            if vowel:
                matra = _ROMAN_TO_GUJARATI_MATRAS[vowel]
                if matra:
                    output.append(matra)
                i += len(vowel)
            else:
                next_key, _ = _match_roman_consonant(lower, i)
                if next_key:
                    output.append(_GUJARATI_VIRAMA)
            continue

        output.append(word[i])
        i += 1

    return "".join(output)


def _latin_text_to_gujarati(text):
    tokens = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
    output = []
    for token in tokens:
        if _LATIN_WORD_RE.fullmatch(token):
            output.append(_latin_word_to_gujarati(token))
        else:
            output.append(token)
    return "".join(output)


def _indic_to_english(text, source_code):
    if source_code == "gu":
        return _romanize_gujarati_text(text)
    devanagari_text = (
        text
        if source_code == "hi"
        else UnicodeIndicTransliterator.transliterate(text, source_code, "hi")
    )
    return _simplify_romanized(_romanize_devanagari(devanagari_text))


def _indic_to_target(text, source_code, target_code):
    if target_code == "en":
        return _indic_to_english(text, source_code)
    if source_code == target_code:
        return text
    return UnicodeIndicTransliterator.transliterate(text, source_code, target_code)


def _transliterate_latin_text(text, target_code):
    if target_code == "en":
        return text

    if target_code == "gu":
        return _latin_text_to_gujarati(text)

    devanagari_text = _latin_text_to_devanagari(text)
    if target_code == "hi":
        return devanagari_text

    return _indic_to_target(devanagari_text, "hi", target_code)


def _tokenize_mixed(text):
    if not text:
        return []

    tokens = []
    current_type = _char_type(text[0])
    current_text = [text[0]]

    for ch in text[1:]:
        t = _char_type(ch)
        if t == current_type:
            current_text.append(ch)
            continue
        tokens.append((current_type, "".join(current_text)))
        current_type = t
        current_text = [ch]

    tokens.append((current_type, "".join(current_text)))
    return tokens


def _transliterate_mixed_text(text, target_code):
    output = []

    for token_type, token_text in _tokenize_mixed(text):
        if token_type == "latin":
            output.append(_transliterate_latin_text(token_text, target_code))
        elif token_type in {"hi", "bn", "pa", "gu", "or", "ta", "te", "kn", "ml"}:
            output.append(_indic_to_target(token_text, token_type, target_code))
        else:
            output.append(token_text)

    return "".join(output)


def transliterate_text(text, source_script, target_lang):
    if not text or not text.strip():
        return ""

    source = _normalize_source_script(source_script)
    target = _normalize_target_lang(target_lang)

    if target not in SUPPORTED_TARGETS:
        raise ValueError(
            "Unsupported target language. Use one of: "
            + ", ".join(sorted(SUPPORTED_TARGETS))
        )

    if source == "latin":
        return _transliterate_latin_text(text, target)

    if source == "mixed":
        return _transliterate_mixed_text(text, target)

    return _indic_to_target(text, source, target)
