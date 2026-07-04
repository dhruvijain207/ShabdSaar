import os
import sys
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from django.conf import settings

from api.utils.script_detection import detect_script


def _configure_runtime():
    runtime_home = Path(
        getattr(
            settings,
            "PADDLE_OCR_CACHE_HOME",
            settings.BASE_DIR / ".paddle_runtime",
        )
    )
    model_home = runtime_home / "models"
    cache_home = runtime_home / "cache"
    user_home = runtime_home / "user"
    temp_home = runtime_home / "temp"
    fake_site_home = runtime_home / "fake_site"
    fake_dist_info = fake_site_home / "opencv_contrib_python-4.10.0.84.dist-info"

    for path in (runtime_home, model_home, cache_home, user_home, temp_home, fake_site_home, fake_dist_info):
        path.mkdir(parents=True, exist_ok=True)

    metadata_file = fake_dist_info / "METADATA"
    if not metadata_file.exists():
        metadata_file.write_text(
            "Metadata-Version: 2.1\n"
            "Name: opencv-contrib-python\n"
            "Version: 4.10.0.84\n",
            encoding="utf-8",
        )
    installer_file = fake_dist_info / "INSTALLER"
    if not installer_file.exists():
        installer_file.write_text("shabdsaar\n", encoding="utf-8")
    top_level_file = fake_dist_info / "top_level.txt"
    if not top_level_file.exists():
        top_level_file.write_text("cv2\n", encoding="utf-8")

    sys.path.insert(0, str(fake_site_home))

    # Paddle uses expanduser("~") on Windows during import, so point the
    # effective user profile into the workspace where we definitely have write
    # access.
    os.environ["USERPROFILE"] = str(user_home)
    os.environ["HOME"] = str(user_home)
    os.environ["TMP"] = str(temp_home)
    os.environ["TEMP"] = str(temp_home)
    os.environ["PADDLE_HOME"] = str(model_home)
    os.environ["PADDLE_PDX_CACHE_HOME"] = str(cache_home)
    os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

    model_source = getattr(settings, "PADDLE_OCR_MODEL_SOURCE", "").strip()
    if model_source:
        os.environ["PADDLE_PDX_MODEL_SOURCE"] = model_source


_configure_runtime()

try:
    from paddleocr import PaddleOCR
except Exception:  # pragma: no cover - optional dependency in local setup
    PaddleOCR = None


def is_paddle_ocr_available():
    return bool(PaddleOCR) and bool(getattr(settings, "PADDLE_OCR_ENABLED", True))


def extract_text(image_file, expected_script=""):
    if not is_paddle_ocr_available():
        return ""

    image = _read_image_array(image_file)
    if image is None:
        return ""
    image = _prepare_image(image)

    candidates = []
    for model_lang in _candidate_langs(expected_script):
        predictor = _get_predictor(model_lang)
        if predictor is None:
            continue

        result = _predict_text(predictor, image)
        if not result:
            continue

        text, avg_score = result
        cleaned = _clean_text(text)
        if not cleaned:
            continue

        candidate_score = _score_candidate(
            cleaned,
            avg_score=avg_score,
            model_lang=model_lang,
            expected_script=expected_script,
        )
        candidates.append((candidate_score, cleaned))

    if not candidates:
        return ""

    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


@lru_cache(maxsize=4)
def _get_predictor(model_lang):
    if not is_paddle_ocr_available():
        return None

    try:
        return PaddleOCR(
            lang=model_lang,
            ocr_version="PP-OCRv5",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            text_det_limit_side_len=1600,
            text_rec_score_thresh=0.25,
        )
    except Exception:
        return None


def _predict_text(predictor, image):
    try:
        results = predictor.predict(image)
    except Exception:
        return None

    if not results:
        return None

    first = results[0]
    rec_texts = list(first.get("rec_texts") or [])
    rec_scores = list(first.get("rec_scores") or [])
    dt_polys = list(first.get("dt_polys") or [])

    entries = []
    for idx, text in enumerate(rec_texts):
        raw_text = (text or "").strip()
        if not raw_text:
            continue

        try:
            score = float(rec_scores[idx])
        except Exception:
            score = 0.0

        if score < 0.22:
            continue

        top = _poly_top(dt_polys[idx]) if idx < len(dt_polys) else float(idx * 50)
        left = _poly_left(dt_polys[idx]) if idx < len(dt_polys) else 0.0
        entries.append((top, left, raw_text, score))

    if not entries:
        return None

    entries.sort(key=lambda item: (item[0], item[1]))
    lines = _group_lines(entries)
    text = "\n".join(lines).strip()
    avg_score = sum(item[3] for item in entries) / len(entries)
    return text, avg_score


def _group_lines(entries):
    if not entries:
        return []

    lines = []
    current_top = entries[0][0]
    current = []

    for top, left, text, _ in entries:
        if current and abs(top - current_top) > 26:
            lines.append(" ".join(part for _, part in sorted(current)).strip())
            current = []
            current_top = top

        current.append((left, text))
        current_top = (current_top + top) / 2 if current else top

    if current:
        lines.append(" ".join(part for _, part in sorted(current)).strip())

    return [line for line in lines if line]


def _poly_top(poly):
    try:
        points = np.array(poly, dtype=float)
        return float(np.min(points[:, 1]))
    except Exception:
        return 0.0


def _poly_left(poly):
    try:
        points = np.array(poly, dtype=float)
        return float(np.min(points[:, 0]))
    except Exception:
        return 0.0


def _candidate_langs(expected_script):
    value = (expected_script or "").strip().lower()
    if value in {"english", "latin"}:
        return ["en"]
    if value in {"hindi", "devanagari"}:
        return ["hi"]
    if value == "gujarati":
        return []
    return ["en", "hi"]


def _score_candidate(text, avg_score, model_lang, expected_script):
    detected_script, confidence = detect_script(text)
    latin_chars = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    devanagari_chars = sum(1 for ch in text if "\u0900" <= ch <= "\u097F")
    gujarati_chars = sum(1 for ch in text if "\u0A80" <= ch <= "\u0AFF")
    digits = sum(1 for ch in text if ch.isdigit())
    symbols = sum(
        1 for ch in text if not ch.isalnum() and not ch.isspace() and ch not in {"-", ",", "."}
    )

    score = (avg_score * 100.0) + (len(text) * 1.2)
    score -= digits * 3.0
    score -= symbols * 2.5
    score -= gujarati_chars * 1.0

    if model_lang == "en":
        score += latin_chars * 4.5
        score -= devanagari_chars * 3.0
        if detected_script == "Latin":
            score += 18.0 + (confidence * 12.0)
    elif model_lang == "hi":
        score += devanagari_chars * 4.2
        score -= latin_chars * 1.5
        if detected_script == "Devanagari":
            score += 18.0 + (confidence * 12.0)

    expected = (expected_script or "").strip().lower()
    if expected in {"english", "latin"} and model_lang == "en":
        score += 40.0
    if expected in {"hindi", "devanagari"} and model_lang == "hi":
        score += 40.0
    if expected == "auto" and detected_script not in {"Unknown", "Mixed"}:
        score += 10.0

    return score


def _clean_text(text):
    if not text:
        return ""

    lines = []
    for raw_line in text.replace("\x0c", "").splitlines():
        line = " ".join(raw_line.split()).strip()
        if not line:
            continue
        if len(line) == 1 and not line.isalnum():
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def _read_image_array(image_file):
    try:
        if hasattr(image_file, "seek"):
            image_file.seek(0)
        data = image_file.read()
        if hasattr(image_file, "seek"):
            image_file.seek(0)
        if not data:
            return None
        image = Image.open(BytesIO(data)).convert("RGB")
        return np.array(image)
    except Exception:
        return None


def _prepare_image(image):
    cropped = _crop_dark_borders(image)
    return _resize_large_image(cropped, max_side=1600)


def _crop_dark_borders(image):
    if image.size == 0:
        return image

    gray = image.mean(axis=2)
    mask = gray > 18
    coords = np.argwhere(mask)
    if coords.size == 0:
        return image

    y_min, x_min = coords.min(axis=0)
    y_max, x_max = coords.max(axis=0)

    h, w = image.shape[:2]
    crop_h = y_max - y_min + 1
    crop_w = x_max - x_min + 1
    if crop_h * crop_w < h * w * 0.1:
        return image

    pad_y = max(int(crop_h * 0.04), 8)
    pad_x = max(int(crop_w * 0.04), 8)
    y1 = max(int(y_min) - pad_y, 0)
    y2 = min(int(y_max) + pad_y + 1, h)
    x1 = max(int(x_min) - pad_x, 0)
    x2 = min(int(x_max) + pad_x + 1, w)
    return image[y1:y2, x1:x2]


def _resize_large_image(image, max_side=1600):
    h, w = image.shape[:2]
    current_max = max(h, w)
    if current_max <= max_side:
        return image

    scale = max_side / float(current_max)
    new_size = (max(int(w * scale), 1), max(int(h * scale), 1))
    resized = Image.fromarray(image).resize(new_size, Image.Resampling.LANCZOS)
    return np.array(resized)
