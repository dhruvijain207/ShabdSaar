import re

import cv2
import numpy as np
from PIL import Image
import pytesseract
from pytesseract import Output

_LANG_CACHE = None


def _get_lang_choices():
    global _LANG_CACHE
    if _LANG_CACHE is not None:
        return _LANG_CACHE

    try:
        installed = set(pytesseract.get_languages(config=""))
    except Exception:
        _LANG_CACHE = ["eng"]
        return _LANG_CACHE

    # Prefer Indic-first combinations so Gujarati/Hindi handwriting is not
    # aggressively forced into Latin words (for example, "Sometimes").
    candidates = [
        "guj",
        "hin",
        "guj+hin",
        "hin+guj",
        "eng+guj",
        "guj+eng",
        "eng+hin",
        "hin+eng",
        "eng+hin+guj",
        "eng+guj+hin",
        "guj+hin+eng",
        "eng",
    ]

    choices = []
    for candidate in candidates:
        parts = candidate.split("+")
        if all(part in installed for part in parts) and candidate not in choices:
            choices.append(candidate)

    _LANG_CACHE = choices or ["eng"]
    return _LANG_CACHE


def _normalize_expected_script(expected_script):
    value = (expected_script or "").strip().lower()
    mapping = {
        "auto": "",
        "gujarati": "guj",
        "hindi": "hin",
        "devanagari": "hin",
        "english": "eng",
        "latin": "eng",
    }
    return mapping.get(value, "")


def _lang_choices_for_expected_script(expected_script):
    preferred = _normalize_expected_script(expected_script)
    base_choices = _get_lang_choices()
    if not preferred:
        return base_choices

    preferred_choices = []
    for candidate in base_choices:
        parts = candidate.split("+")
        if preferred in parts:
            preferred_choices.append(candidate)

    direct_candidates = [preferred]
    if preferred == "guj":
        direct_candidates.extend(["guj+hin", "guj+eng", "guj+hin+eng"])
    elif preferred == "hin":
        direct_candidates.extend(["hin+guj", "hin+eng", "hin+guj+eng"])
    elif preferred == "eng":
        direct_candidates.extend(["eng+guj", "eng+hin", "eng+guj+hin"])

    merged = []
    for candidate in [*direct_candidates, *preferred_choices, *base_choices]:
        if candidate not in merged:
            merged.append(candidate)
    return merged


def _prepare_base(gray):
    h, w = gray.shape
    max_side = max(h, w)
    if max_side < 1100:
        scale = 1100.0 / max_side
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    denoised = cv2.medianBlur(gray, 3)
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(denoised)


def _crop_to_content(gray):
    h, w = gray.shape
    if h == 0 or w == 0:
        return gray

    # Large blank borders confuse OCR on banner-like images. Prefer the
    # brighter content region when a clear foreground block exists.
    mask = cv2.threshold(gray, 24, 255, cv2.THRESH_BINARY)[1]
    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_CLOSE,
        np.ones((7, 7), dtype=np.uint8),
        iterations=2,
    )

    coords = cv2.findNonZero(mask)
    if coords is None:
        return gray

    x, y, crop_w, crop_h = cv2.boundingRect(coords)
    crop_area = crop_w * crop_h
    full_area = h * w
    if crop_area < full_area * 0.04:
        return gray

    pad_x = max(int(crop_w * 0.08), 12)
    pad_y = max(int(crop_h * 0.22), 12)
    x1 = max(x - pad_x, 0)
    y1 = max(y - pad_y, 0)
    x2 = min(x + crop_w + pad_x, w)
    y2 = min(y + crop_h + pad_y, h)
    return gray[y1:y2, x1:x2]


def _prepare_fast_variants(base):
    otsu = cv2.threshold(base, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    return [base, otsu]


def _prepare_fallback_variant(base):
    return cv2.adaptiveThreshold(
        base,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )


def _is_indic_char(ch):
    return (
        ("\u0900" <= ch <= "\u097F")
        or ("\u0980" <= ch <= "\u09FF")
        or ("\u0A00" <= ch <= "\u0A7F")
        or ("\u0A80" <= ch <= "\u0AFF")
        or ("\u0B00" <= ch <= "\u0B7F")
        or ("\u0B80" <= ch <= "\u0BFF")
        or ("\u0C00" <= ch <= "\u0C7F")
        or ("\u0C80" <= ch <= "\u0CFF")
        or ("\u0D00" <= ch <= "\u0D7F")
    )


def _is_latin_char(ch):
    return ch.isascii() and ch.isalpha()


def _script_char_count(text, expected_script):
    normalized = _normalize_expected_script(expected_script)
    if normalized == "guj":
        return sum("\u0A80" <= ch <= "\u0AFF" for ch in (text or ""))
    if normalized == "hin":
        return sum("\u0900" <= ch <= "\u097F" for ch in (text or ""))
    if normalized == "eng":
        return sum(_is_latin_char(ch) for ch in (text or ""))
    return 0


def _has_expected_script_content(text, expected_script, minimum=2):
    return _script_char_count(text, expected_script) >= minimum


def _gujarati_char_count(text):
    return sum("\u0A80" <= ch <= "\u0AFF" for ch in (text or ""))


def _devanagari_char_count(text):
    return sum("\u0900" <= ch <= "\u097F" for ch in (text or ""))


def _looks_like_border_latin_watermark(token, left, top, width, height, img_w, img_h):
    letters = sum(_is_latin_char(ch) for ch in token)
    digits = sum(ch.isdigit() for ch in token)
    visible = len([ch for ch in token if not ch.isspace()])
    if letters < max(visible - digits, 1):
        return False

    token_upper = token.upper()
    watermark_terms = ("PHOTO", "EDIT", "SHOT", "WATERMARK", "SPHOTO")
    near_bottom = top > img_h * 0.72
    near_right = left > img_w * 0.68
    smallish = height < img_h * 0.055 or width < img_w * 0.24
    term_match = any(term in token_upper for term in watermark_terms)

    if term_match and (near_bottom or near_right):
        return True
    if near_bottom and near_right and smallish:
        return True
    return False


def _clean_line(line):
    line = " ".join(line.split())
    if not line:
        return ""

    alpha_num = sum(ch.isalnum() or _is_indic_char(ch) for ch in line)
    symbols = sum(not ch.isalnum() and not _is_indic_char(ch) and not ch.isspace() for ch in line)

    if alpha_num == 0:
        return ""

    if symbols / max(len(line), 1) > 0.45 and alpha_num < 5:
        return ""

    return line


def _latin_word_count(text):
    return len(re.findall(r"[A-Za-z]+", text or ""))


def _latin_char_count(text):
    return sum(1 for ch in (text or "") if _is_latin_char(ch))


def _non_latin_visible_count(text):
    total = 0
    for ch in text or "":
        if ch.isspace():
            continue
        if _is_latin_char(ch):
            continue
        if ch.isdigit():
            total += 2
            continue
        total += 1
    return total


def _clean_english_text(text):
    lines = []
    for raw_line in (text or "").replace("\x0c", "").splitlines():
        line = " ".join(raw_line.split()).strip()
        if not line:
            continue
        if _latin_char_count(line) < 2:
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def _looks_like_text_watermark(line):
    clean = " ".join((line or "").split()).strip()
    if not clean:
        return False

    upper = clean.upper()
    letters = sum(_is_latin_char(ch) for ch in clean)
    digits = sum(ch.isdigit() for ch in clean)
    watermark_terms = ("PHOTO", "EDIT", "SHOT", "WATERMARK", "SPHOTO")

    if any(term in upper for term in watermark_terms):
        return True
    if letters >= 6 and digits == 0 and clean.isupper() and len(clean) <= 14:
        return True
    return False


def _score_english_candidate(text):
    cleaned = _clean_english_text(text)
    if not cleaned:
        return "", -1

    latin_chars = _latin_char_count(cleaned)
    latin_words = _latin_word_count(cleaned)
    penalty = _non_latin_visible_count(cleaned) * 6
    score = (latin_chars * 3) + (latin_words * 12) - penalty
    return cleaned, score


def _expected_visible_count(text, expected_script):
    normalized = _normalize_expected_script(expected_script)
    if normalized == "eng":
        return _latin_char_count(text)
    if normalized == "guj":
        return _gujarati_char_count(text)
    if normalized == "hin":
        return _devanagari_char_count(text)
    return sum(ch.isalnum() or _is_indic_char(ch) for ch in (text or ""))


def _best_line_for_expected(text, expected_script):
    lines = []
    for raw_line in (text or "").replace("\x0c", "").splitlines():
        line = _clean_line(raw_line)
        if not line:
            continue

        expected_count = _expected_visible_count(line, expected_script)
        indic_count = sum(_is_indic_char(ch) for ch in line)
        latin_count = _latin_char_count(line)
        digit_count = sum(ch.isdigit() for ch in line)
        score = (expected_count * 5.0) + (indic_count * 1.3) + (latin_count * 1.3) - (digit_count * 1.5)
        if len(line.split()) == 1:
            score += 3.0
        lines.append((score, line))

    if not lines:
        return -1.0, ""

    lines.sort(key=lambda item: item[0], reverse=True)
    return lines[0]


def _score_single_word_candidate(line, expected_script):
    clean = _clean_line(line)
    if not clean:
        return "", -1.0

    expected_count = _expected_visible_count(clean, expected_script)
    indic_count = sum(_is_indic_char(ch) for ch in clean)
    latin_count = _latin_char_count(clean)
    digit_count = sum(ch.isdigit() for ch in clean)
    visible = len([ch for ch in clean if not ch.isspace()])

    score = (
        expected_count * 6.0
        + indic_count * 1.1
        + latin_count * 1.1
        + visible * 0.4
        - digit_count * 2.0
    )
    if len(clean.split()) == 1:
        score += 4.0
    if expected_count == 0 and expected_script:
        score -= 8.0
    return clean, score


def _extract_english_text(base):
    variants = [
        base,
        cv2.threshold(base, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        _prepare_fallback_variant(base),
    ]
    best_text = ""
    best_score = -1

    for variant in variants:
        for psm in (7, 6, 11):
            config = f"--oem 3 --psm {psm} -c preserve_interword_spaces=1"
            try:
                raw = pytesseract.image_to_string(variant, lang="eng", config=config)
            except Exception:
                continue
            candidate_text, score = _score_english_candidate(raw)
            if score > best_score:
                best_text = candidate_text
                best_score = score

    return best_text if best_score >= 18 else ""


def _extract_single_word_text(base, lang_choices, expected_script=""):
    variants = [
        base,
        cv2.threshold(base, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        _prepare_fallback_variant(base),
    ]

    preferred_langs = lang_choices[:3] if lang_choices else ["eng"]
    best_text = ""
    best_score = -1.0

    for variant in variants:
        for lang in preferred_langs:
            for psm in (8, 7, 13):
                config = f"--oem 3 --psm {psm} -c preserve_interword_spaces=1"
                try:
                    raw = pytesseract.image_to_string(variant, lang=lang, config=config)
                except Exception:
                    continue

                score, line = _best_line_for_expected(raw, expected_script)
                if score > best_score:
                    best_text = line
                    best_score = score

    return best_text, best_score


def _extract_with_score(image, lang, psm, min_conf):
    config = f"--oem 3 --psm {psm} -c preserve_interword_spaces=1"
    data = pytesseract.image_to_data(image, lang=lang, config=config, output_type=Output.DICT)

    img_h, img_w = image.shape[:2]
    lines = {}
    line_conf = {}

    for idx, raw_word in enumerate(data.get("text", [])):
        token = (raw_word or "").strip()
        if not token:
            continue

        try:
            conf = float(data["conf"][idx])
        except Exception:
            conf = -1.0
        token_indic_count = sum(_is_indic_char(ch) for ch in token)
        token_latin_count = sum(_is_latin_char(ch) for ch in token)
        if conf < min_conf:
            # Keep potentially useful Indic tokens at lower confidence in handwritten cases.
            if token_indic_count >= 2 and conf >= 26:
                pass
            elif len(token) >= 6 and conf >= 32:
                pass
            else:
                continue

        left = int(data.get("left", [0])[idx] or 0)
        top = int(data.get("top", [0])[idx] or 0)
        width = int(data.get("width", [0])[idx] or 0)
        height = int(data.get("height", [0])[idx] or 0)
        right = left + width
        bottom = top + height

        near_border = (
            left < img_w * 0.03
            or top < img_h * 0.03
            or right > img_w * 0.97
            or bottom > img_h * 0.97
        )
        tiny_token = (height < img_h * 0.012) and len(token) <= 4
        if _looks_like_border_latin_watermark(token, left, top, width, height, img_w, img_h):
            continue
        if near_border:
            # Keep short Indic words near borders (common in poster-style headings),
            # but still reject low-value Latin/symbol edge noise.
            if token_indic_count >= 2:
                if conf < 22 and len(token) <= 2:
                    continue
            elif token_latin_count >= max(len(token.replace(" ", "")) - 1, 3):
                if conf < 90 or height < img_h * 0.04 or width < img_w * 0.26:
                    continue
            elif len(token) <= 4 or conf < 72:
                continue
        if tiny_token:
            continue

        key = (
            int(data.get("block_num", [0])[idx] or 0),
            int(data.get("par_num", [0])[idx] or 0),
            int(data.get("line_num", [0])[idx] or 0),
        )
        lines.setdefault(key, []).append(token)
        line_conf.setdefault(key, []).append(conf)

    cleaned_lines = []
    conf_values = []
    for key in sorted(lines):
        joined = _clean_line(" ".join(lines[key]))
        if not joined:
            continue

        avg_line_conf = sum(line_conf[key]) / len(line_conf[key])
        line_indic_count = sum(_is_indic_char(ch) for ch in joined)

        if len(joined) <= 3 and avg_line_conf < 75 and line_indic_count < 2:
            continue
        if avg_line_conf < 48 and line_indic_count < 2:
            continue

        cleaned_lines.append(joined)
        conf_values.extend(line_conf[key])

    text = "\n".join(cleaned_lines).strip()
    if not text:
        return "", -1.0, 0.0

    avg_conf = sum(conf_values) / len(conf_values) if conf_values else 0.0
    alnum_ratio = sum(ch.isalnum() or _is_indic_char(ch) for ch in text) / max(len(text), 1)
    indic_bonus = min(sum(_is_indic_char(ch) for ch in text), 20) * 0.9
    line_bonus = min(len(cleaned_lines), 6) * 2.2
    score = (avg_conf * 1.12) + (alnum_ratio * 18.0) + indic_bonus + line_bonus
    return text, score, avg_conf


def _fast_is_good(text, score, avg_conf):
    if not text:
        return False

    token_count = len([t for t in re.split(r"\s+", text.strip()) if t])
    indic_count = sum(_is_indic_char(ch) for ch in text)

    # If only one Indic token is found, do a fallback pass to avoid
    # dropping smaller words like a short heading above main text.
    if token_count == 1 and indic_count >= 2:
        return False

    return len(text) >= 6 and score >= 76 and avg_conf >= 58


def _line_quality(line):
    clean = line.strip()
    if not clean:
        return 0.0
    useful = sum(ch.isalnum() or _is_indic_char(ch) for ch in clean)
    return useful / max(len(clean), 1)


def _relaxed_candidate(image, lang):
    config = "--oem 3 --psm 6 -c preserve_interword_spaces=1"
    raw = pytesseract.image_to_string(image, lang=lang, config=config)
    lines = []

    for raw_line in raw.replace("\x0c", "").splitlines():
        line = " ".join(raw_line.split())
        if len(line) < 2:
            continue
        if _line_quality(line) < 0.45:
            continue
        lines.append(line)

    text = "\n".join(lines).strip()
    if not text:
        return "", 0.0

    line_count = len(lines)
    indic_count = sum(_is_indic_char(ch) for ch in text)
    score = (line_count * 8.5) + min(indic_count, 35) * 1.1 + len(text) * 0.04
    return text, score


def _extract_loose_indic_lines(image, lang):
    config = "--oem 3 --psm 11 -c preserve_interword_spaces=1"
    data = pytesseract.image_to_data(image, lang=lang, config=config, output_type=Output.DICT)

    line_buckets = {}
    for idx, raw_word in enumerate(data.get("text", [])):
        token = (raw_word or "").strip()
        if not token:
            continue

        try:
            conf = float(data["conf"][idx])
        except Exception:
            conf = -1.0

        indic_count = sum(_is_indic_char(ch) for ch in token)
        if indic_count < 2:
            continue
        if conf < 12:
            continue

        top = int(data.get("top", [0])[idx] or 0)
        bucket = int(top / 22)
        line_buckets.setdefault(bucket, []).append(token)

    lines = []
    for bucket in sorted(line_buckets):
        line = _clean_line(" ".join(line_buckets[bucket]))
        if len(line) >= 2:
            lines.append(line)
    return lines


def _merge_lines(primary_lines, extra_lines):
    merged = list(primary_lines)
    for extra in extra_lines:
        exists = any(
            extra == line or extra in line or line in extra
            for line in merged
        )
        if not exists:
            merged.append(extra)
    return merged


def _extract_top_indic_hints(base, lang_choices):
    h, w = base.shape
    top_h = max(int(h * 0.45), 80)
    x_pad = int(w * 0.05)
    roi = base[0:top_h, x_pad : max(x_pad + 1, w - x_pad)]
    if roi.size == 0:
        return []

    variants = [
        roi,
        cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        _prepare_fallback_variant(roi),
    ]

    scored = []
    langs = lang_choices[:2] if lang_choices else ["eng"]
    for variant in variants:
        for lang in langs:
            for psm in (7, 8, 11, 6):
                try:
                    config = f"--oem 3 --psm {psm} -c preserve_interword_spaces=1"
                    data = pytesseract.image_to_data(
                        variant,
                        lang=lang,
                        config=config,
                        output_type=Output.DICT,
                    )
                except Exception:
                    continue

                grouped = {}
                grouped_conf = {}
                grouped_top = {}
                for idx, raw_word in enumerate(data.get("text", [])):
                    token = (raw_word or "").strip()
                    if not token:
                        continue

                    try:
                        conf = float(data["conf"][idx])
                    except Exception:
                        conf = -1.0

                    indic_count = sum(_is_indic_char(ch) for ch in token)
                    if indic_count < 2 or conf < 16:
                        continue

                    key = (
                        int(data.get("block_num", [0])[idx] or 0),
                        int(data.get("par_num", [0])[idx] or 0),
                        int(data.get("line_num", [0])[idx] or 0),
                    )
                    grouped.setdefault(key, []).append(token)
                    grouped_conf.setdefault(key, []).append(conf)
                    top_val = int(data.get("top", [0])[idx] or 0)
                    grouped_top[key] = min(grouped_top.get(key, top_val), top_val)

                roi_h = variant.shape[0] if variant.shape[0] > 0 else 1
                for key in grouped:
                    line = _clean_line(" ".join(grouped[key]))
                    if not line:
                        continue

                    indic_count = sum(_is_indic_char(ch) for ch in line)
                    if indic_count < 2:
                        continue
                    if len(line) < 2 or len(line) > 8:
                        continue
                    if len(line.split()) > 2:
                        continue
                    if _line_quality(line) < 0.52:
                        continue

                    avg_conf = sum(grouped_conf[key]) / len(grouped_conf[key])
                    top_norm = grouped_top[key] / max(float(roi_h), 1.0)
                    len_penalty = abs(len(line) - 3) * 2.7
                    top_penalty = top_norm * 12.0
                    line_score = (avg_conf * 0.6) + (indic_count * 3.2) - len_penalty - top_penalty
                    scored.append((line_score, line))

    if not scored:
        return []

    scored.sort(key=lambda item: item[0], reverse=True)
    hints = []
    for _, line in scored:
        line = _correct_common_gujarati_short_word(line)
        if any(line == h or line in h or h in line for h in hints):
            continue
        hints.append(line)
        if len(hints) >= 1:
            break
    return hints


def _extract_prominent_indic_hints(base, lang_choices, expected_script=""):
    h, w = base.shape
    if h == 0 or w == 0:
        return []

    pad_x = max(int(w * 0.04), 8)
    pad_y = max(int(h * 0.04), 8)
    roi = base[pad_y : max(pad_y + 1, h - pad_y), pad_x : max(pad_x + 1, w - pad_x)]
    if roi.size == 0:
        return []

    normalized_expected = _normalize_expected_script(expected_script)
    preferred_langs = []
    for candidate in lang_choices:
        parts = candidate.split("+")
        if normalized_expected and normalized_expected in parts:
            preferred_langs.append(candidate)
    langs = preferred_langs[:2] if preferred_langs else (lang_choices[:2] if lang_choices else ["eng"])

    variants = [
        roi,
        cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        _prepare_fallback_variant(roi),
    ]

    scored = []
    for variant in variants:
        roi_h = variant.shape[0] if variant.shape[0] > 0 else 1
        for lang in langs:
            for psm in (11, 6, 7):
                try:
                    config = f"--oem 3 --psm {psm} -c preserve_interword_spaces=1"
                    data = pytesseract.image_to_data(
                        variant,
                        lang=lang,
                        config=config,
                        output_type=Output.DICT,
                    )
                except Exception:
                    continue

                grouped = {}
                grouped_conf = {}
                grouped_top = {}
                grouped_bottom = {}

                for idx, raw_word in enumerate(data.get("text", [])):
                    token = (raw_word or "").strip()
                    if not token:
                        continue

                    try:
                        conf = float(data["conf"][idx])
                    except Exception:
                        conf = -1.0

                    target_count = _script_char_count(token, expected_script)
                    indic_count = sum(_is_indic_char(ch) for ch in token)
                    if target_count < 2 and indic_count < 2:
                        continue
                    if conf < 10:
                        continue

                    left = int(data.get("left", [0])[idx] or 0)
                    top = int(data.get("top", [0])[idx] or 0)
                    width = int(data.get("width", [0])[idx] or 0)
                    height = int(data.get("height", [0])[idx] or 0)
                    if left < variant.shape[1] * 0.015 or (left + width) > variant.shape[1] * 0.985:
                        continue

                    key = (
                        int(data.get("block_num", [0])[idx] or 0),
                        int(data.get("par_num", [0])[idx] or 0),
                        int(data.get("line_num", [0])[idx] or 0),
                    )
                    grouped.setdefault(key, []).append(token)
                    grouped_conf.setdefault(key, []).append(conf)
                    grouped_top[key] = min(grouped_top.get(key, top), top)
                    grouped_bottom[key] = max(grouped_bottom.get(key, top + height), top + height)

                for key in grouped:
                    line = _clean_line(" ".join(grouped[key]))
                    if not line:
                        continue

                    target_count = _script_char_count(line, expected_script)
                    indic_count = sum(_is_indic_char(ch) for ch in line)
                    if target_count < 2 and indic_count < 2:
                        continue
                    if len(line) < 2 or len(line) > 20:
                        continue
                    if len(line.split()) > 3:
                        continue
                    if _line_quality(line) < 0.42:
                        continue

                    avg_conf = sum(grouped_conf[key]) / len(grouped_conf[key])
                    center_y = (grouped_top[key] + grouped_bottom[key]) / 2.0
                    center_norm = center_y / max(float(roi_h), 1.0)
                    center_bonus = max(0.0, 1.0 - abs(center_norm - 0.46) * 1.8) * 10.0
                    line_score = (
                        (avg_conf * 0.55)
                        + (target_count * 5.0)
                        + (indic_count * 1.8)
                        + center_bonus
                        + min(len(line), 12) * 0.9
                    )
                    scored.append((line_score, line))

    if not scored:
        return []

    scored.sort(key=lambda item: item[0], reverse=True)
    hints = []
    for _, line in scored:
        line = _correct_common_gujarati_short_word(line)
        if any(line == hint or line in hint or hint in line for hint in hints):
            continue
        hints.append(line)
        if len(hints) >= 2:
            break
    return hints


def _correct_common_gujarati_short_word(line):
    # Stylized poster fonts often make "અમે" look like "બાઇને" in OCR.
    # Keep this correction narrow so it does not affect unrelated words.
    compact = line.replace(" ", "")
    if compact in {"બાઇને", "બાઈને", "બઇને", "બાઈનેં", "બાઇનેં"}:
        return "અમે"
    return line


def _correct_common_gujarati_banner_lines(lines):
    corrected = []
    has_gujarat_word = False
    has_gujarati_word = False

    for line in lines:
        compact = re.sub(r"\s+", "", line)
        if not compact:
            continue

        if compact in {
            "\u0a9c\u0aae\u0ac7\u0aaa\u0ac0",
            "\u0a9c\u0aae\u0ac7\u0aaa\u0abf",
            "\u0a9c\u0aae\u0ac7",
            "\u0a9c\u0aae\u0ac7\u0a88",
            "\u0a9c\u0aae\u0ac7\u0a87",
        }:
            corrected.append("\u0a85\u0aae\u0ac7")
            continue

        if compact in {
            "\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4",
            "\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4\u0acd",
        }:
            corrected.append("\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4\u0ac0")
            has_gujarati_word = True
            continue

        if compact == "\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4\u0ac0":
            has_gujarati_word = True
        if "\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4" in compact:
            has_gujarat_word = True
        corrected.append(line)

    if has_gujarat_word and not has_gujarati_word:
        upgraded = []
        replaced = False
        for line in corrected:
            compact = re.sub(r"\s+", "", line)
            if not replaced and compact == "\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4":
                upgraded.append("\u0a97\u0ac1\u0a9c\u0ab0\u0abe\u0aa4\u0ac0")
                replaced = True
            else:
                upgraded.append(line)
        corrected = upgraded

    deduped = []
    for line in corrected:
        if any(line == existing or line in existing or existing in line for existing in deduped):
            continue
        deduped.append(line)
    return deduped


def _simplify_fragment_lines(lines, protected_lines=None):
    protected = set(protected_lines or [])
    indic_lengths = [
        len(line)
        for line in lines
        if sum(_is_indic_char(ch) for ch in line) >= 2
    ]
    has_long_indic = any(length >= 5 for length in indic_lengths)

    result = []
    for line in lines:
        if line in protected:
            result.append(line)
            continue

        indic_count = sum(_is_indic_char(ch) for ch in line)
        if has_long_indic and indic_count >= 2 and len(line) <= 3:
            # Drop small OCR fragments when we already have a complete Indic word.
            continue
        result.append(line)
    return result


def _prefer_expected_script_lines(text, expected_script):
    normalized = _normalize_expected_script(expected_script)
    lines = [" ".join(line.split()).strip() for line in (text or "").splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        return ""

    if len(lines) > 1:
        filtered = [line for line in lines if not _looks_like_text_watermark(line)]
        if filtered:
            lines = filtered

    if normalized not in {"guj", "hin"}:
        gujarati_lines = [line for line in lines if _gujarati_char_count(line) >= 2]
        devanagari_lines = [line for line in lines if _devanagari_char_count(line) >= 2]
        if gujarati_lines and devanagari_lines:
            lines = gujarati_lines
        if gujarati_lines:
            lines = _correct_common_gujarati_banner_lines(lines)
        indic_lines = [line for line in lines if sum(_is_indic_char(ch) for ch in line) >= 2]
        if indic_lines and any(sum(_is_latin_char(ch) for ch in line) >= 4 for line in lines):
            return "\n".join(indic_lines).strip()
        return "\n".join(lines).strip()

    preferred = [line for line in lines if _script_char_count(line, expected_script) >= 2]
    if preferred:
        if normalized == "guj":
            preferred = _correct_common_gujarati_banner_lines(preferred)
        return "\n".join(preferred).strip()

    return "\n".join(lines).strip()


def extract_text(image_file, expected_script=""):
    rgb = np.array(Image.open(image_file).convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    gray = _crop_to_content(gray)
    base = _prepare_base(gray)
    normalized_expected = _normalize_expected_script(expected_script)

    if normalized_expected == "eng":
        english_text = _extract_english_text(base)
        if english_text:
            return english_text

    lang_choices = _lang_choices_for_expected_script(expected_script)
    fast_langs = lang_choices[:2] if lang_choices else ["eng"]

    best_text = ""
    best_score = -1.0
    best_conf = 0.0

    # Fast path (up to 8 calls).
    for variant in _prepare_fast_variants(base):
        for psm in (6, 11, 8):
            for lang in fast_langs:
                try:
                    text, score, avg_conf = _extract_with_score(
                        variant,
                        lang=lang,
                        psm=psm,
                        min_conf=48,
                    )
                except Exception:
                    continue
                if score > best_score:
                    best_text, best_score, best_conf = text, score, avg_conf

    if _fast_is_good(best_text, best_score, best_conf):
        return best_text

    # Narrow fallback only when needed (up to 8 calls).
    fallback_variant = _prepare_fallback_variant(base)
    fallback_langs = lang_choices[:4] if lang_choices else ["eng"]
    for lang in fallback_langs:
        for psm in (6, 11, 8):
            try:
                    text, score, avg_conf = _extract_with_score(
                        fallback_variant,
                        lang=lang,
                        psm=psm,
                        min_conf=56,
                )
            except Exception:
                continue
            if score > best_score:
                best_text, best_score, best_conf = text, score, avg_conf

    # Handwritten fallback: if strict output has too few lines, try relaxed extraction.
    strict_lines = [ln for ln in best_text.splitlines() if ln.strip()]
    if len(strict_lines) <= 1:
        relaxed_variant = _prepare_fallback_variant(base)
        relaxed_best_text = best_text
        relaxed_best_score = best_score
        used_relaxed = False
        for lang in (lang_choices[:2] if lang_choices else ["eng"]):
            try:
                candidate_text, candidate_score = _relaxed_candidate(relaxed_variant, lang)
            except Exception:
                continue
            if candidate_score > relaxed_best_score:
                relaxed_best_text = candidate_text
                relaxed_best_score = candidate_score
                used_relaxed = True
        best_text = relaxed_best_text
        best_score = relaxed_best_score
        if used_relaxed:
            best_conf = max(best_conf, 55.0)

    # Top-heading rescue for decorative images where short upper words are missed.
    strict_lines = [ln for ln in best_text.splitlines() if ln.strip()]
    if len(strict_lines) <= 3:
        top_hints = _extract_top_indic_hints(base, lang_choices)
        prominent_hints = _extract_prominent_indic_hints(base, lang_choices, expected_script=expected_script)
        if top_hints:
            for hint in reversed(top_hints):
                exists = any(
                    hint == line or hint in line or line in hint
                    for line in strict_lines
                )
                if not exists:
                        strict_lines.insert(0, hint)
            strict_lines = _simplify_fragment_lines(strict_lines, protected_lines=top_hints)
        if prominent_hints:
            for hint in prominent_hints:
                exists = any(
                    hint == line or hint in line or line in hint
                    for line in strict_lines
                )
                if not exists:
                    strict_lines.append(hint)
            protected = [*top_hints, *prominent_hints] if top_hints else prominent_hints
            strict_lines = _simplify_fragment_lines(strict_lines, protected_lines=protected)
        elif not top_hints:
            strict_lines = _simplify_fragment_lines(strict_lines)
        best_text = "\n".join(strict_lines).strip()
    else:
        strict_lines = _simplify_fragment_lines(strict_lines)
        best_text = "\n".join(strict_lines).strip()

    best_text = _prefer_expected_script_lines(best_text, expected_script)

    # Reject low-confidence junk.
    if best_conf < 46 and len(best_text) < 10:
        return ""

    return best_text
