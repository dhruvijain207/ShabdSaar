SCRIPT_RANGES = {
    "Devanagari": ("\u0900", "\u097F"),
    "Bengali": ("\u0980", "\u09FF"),
    "Gurmukhi": ("\u0A00", "\u0A7F"),
    "Gujarati": ("\u0A80", "\u0AFF"),
    "Odia": ("\u0B00", "\u0B7F"),
    "Tamil": ("\u0B80", "\u0BFF"),
    "Telugu": ("\u0C00", "\u0C7F"),
    "Kannada": ("\u0C80", "\u0CFF"),
    "Malayalam": ("\u0D00", "\u0D7F"),
    "Latin": ("A", "z"),
}


def _char_script(ch):
    if ch.isascii() and ch.isalpha():
        return "Latin"

    for script, (start, end) in SCRIPT_RANGES.items():
        if script == "Latin":
            continue
        if start <= ch <= end:
            return script

    return None


def detect_script(text):
    if not text:
        return "Unknown", 0.0

    counts = {script: 0 for script in SCRIPT_RANGES}

    for ch in text:
        script = _char_script(ch)
        if script:
            counts[script] += 1

    total = sum(counts.values())
    if total == 0:
        return "Unknown", 0.0

    detected = max(counts, key=counts.get)
    confidence = counts[detected] / total

    if confidence < 0.55:
        return "Mixed", round(confidence, 2)

    return detected, round(confidence, 2)
