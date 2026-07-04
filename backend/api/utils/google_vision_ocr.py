import os
from functools import lru_cache

from django.conf import settings

try:
    from google.api_core.client_options import ClientOptions
    from google.auth.exceptions import DefaultCredentialsError
    from google.cloud import vision
except Exception:  # pragma: no cover - dependency may be optional in local setup
    ClientOptions = None
    DefaultCredentialsError = Exception
    vision = None


def is_google_vision_available():
    return bool(vision) and bool(getattr(settings, "GOOGLE_CLOUD_VISION_ENABLED", False))


def extract_text(image_file, expected_script=""):
    if not is_google_vision_available():
        return ""

    image_bytes = _read_image_bytes(image_file)
    if not image_bytes:
        return ""

    try:
        client = _get_client()
    except (DefaultCredentialsError, OSError, ValueError):
        return ""
    except Exception:
        return ""

    image = vision.Image(content=image_bytes)
    image_context = vision.ImageContext(language_hints=_language_hints(expected_script))
    timeout = getattr(settings, "GOOGLE_CLOUD_VISION_TIMEOUT", 20)

    try:
        if getattr(settings, "GOOGLE_CLOUD_VISION_USE_DOCUMENT_TEXT", True):
            response = client.document_text_detection(
                image=image,
                image_context=image_context,
                timeout=timeout,
            )
            text = (response.full_text_annotation.text or "").strip()
        else:
            response = client.text_detection(
                image=image,
                image_context=image_context,
                timeout=timeout,
            )
            text = (response.full_text_annotation.text or "").strip()
    except Exception:
        return ""

    if getattr(response, "error", None) and getattr(response.error, "message", ""):
        return ""

    return _clean_text(text)


@lru_cache(maxsize=1)
def _get_client():
    endpoint = getattr(settings, "GOOGLE_CLOUD_VISION_API_ENDPOINT", "").strip()
    if endpoint and ClientOptions is not None:
        return vision.ImageAnnotatorClient(
            client_options=ClientOptions(api_endpoint=endpoint)
        )
    return vision.ImageAnnotatorClient()


def _read_image_bytes(image_file):
    try:
        if hasattr(image_file, "seek"):
            image_file.seek(0)
        data = image_file.read()
        if hasattr(image_file, "seek"):
            image_file.seek(0)
        return data
    except Exception:
        return b""


def _language_hints(expected_script):
    value = (expected_script or "").strip().lower()
    if value in {"english", "latin"}:
        return ["en"]
    if value in {"hindi", "devanagari"}:
        return ["hi", "en"]
    if value == "gujarati":
        return ["gu", "en"]
    return ["en", "hi", "gu"]


def _clean_text(text):
    if not text:
        return ""

    lines = []
    for raw_line in text.replace("\x0c", "").splitlines():
        line = " ".join(raw_line.split()).strip()
        if line:
            lines.append(line)
    return "\n".join(lines).strip()
