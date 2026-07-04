from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import api_view, permission_classes
import pytesseract
from collections import Counter
import re

from .serializers import ImageUploadSerializer, RegisterSerializer
from .models import ScanHistory

from api.utils.google_vision_ocr import (
    extract_text as extract_text_with_google_vision,
    is_google_vision_available,
)
from api.utils.ocr import extract_text, _prefer_expected_script_lines
from api.utils.paddle_ocr import (
    extract_text as extract_text_with_paddle_ocr,
    is_paddle_ocr_available,
)
from api.utils.script_detection import detect_script
from api.utils.transliteration import transliterate_text

# Windows Tesseract path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _is_low_quality_ocr_text(text):
    value = (text or "").strip()
    if not value:
        return True

    visible = [ch for ch in value if not ch.isspace()]
    if len(visible) < 3:
        return True

    ascii_letters = sum(ch.isascii() and ch.isalpha() for ch in visible)
    digits = sum(ch.isdigit() for ch in visible)
    indic_chars = sum("\u0900" <= ch <= "\u0D7F" for ch in visible)

    if ascii_letters == 0 and indic_chars == 0:
        return True

    if digits > max(ascii_letters + indic_chars, 1):
        return True

    if ascii_letters <= 2 and digits >= 2 and indic_chars == 0:
        return True

    counts = Counter(visible)
    most_common = counts.most_common(1)[0][1]
    repetition_ratio = most_common / max(len(visible), 1)
    if repetition_ratio >= 0.5 and len(visible) >= 6:
        return True

    return False


def _best_latin_line(text):
    lines = []
    for raw_line in (text or "").splitlines():
        line = " ".join(raw_line.split()).strip()
        if not line:
            continue
        latin_chars = sum(ch.isascii() and ch.isalpha() for ch in line)
        digits = sum(ch.isdigit() for ch in line)
        indic_chars = sum("\u0900" <= ch <= "\u0D7F" for ch in line)
        score = (latin_chars * 4) - (digits * 2) - (indic_chars * 3)
        if re.search(r"[A-Za-z]{3,}", line):
            score += 15
        lines.append((score, line))

    if not lines:
        return ""

    lines.sort(key=lambda item: item[0], reverse=True)
    best_score, best_line = lines[0]
    return best_line if best_score > 0 else ""


def _normalize_banner_text(text, expected_script, detected_script):
    candidate = (expected_script or "").strip().lower()
    if candidate in {"", "auto"}:
        candidate = (detected_script or "").strip().lower()

    if candidate == "gujarati":
        return _prefer_expected_script_lines(text, "Gujarati")
    if candidate == "devanagari":
        return _prefer_expected_script_lines(text, "Hindi")
    return _prefer_expected_script_lines(text, expected_script)


def _visible_text_length(text):
    return len([ch for ch in (text or "") if not ch.isspace()])


def _gujarati_char_count(text):
    return sum("\u0A80" <= ch <= "\u0AFF" for ch in (text or ""))


def _latin_char_count(text):
    return sum(ch.isascii() and ch.isalpha() for ch in (text or ""))


def _should_try_gujarati_rescue(text, script, expected_script):
    expected = (expected_script or "").strip().lower()
    if expected not in {"", "auto", "gujarati"}:
        return False

    normalized_script = (script or "").strip().lower()
    visible = _visible_text_length(text)
    gujarati_chars = _gujarati_char_count(text)

    if gujarati_chars >= 2:
        return False
    if normalized_script == "gujarati":
        return False
    if normalized_script == "devanagari" and visible <= 18:
        return True
    if normalized_script in {"unknown", "mixed"} and visible <= 18:
        return True
    return False


def _rewind_upload(uploaded_file):
    try:
        uploaded_file.seek(0)
    except Exception:
        pass


# ---------------- REGISTER ----------------
class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        user = serializer.save()
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "status": "success",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "username": user.username,
            },
            status=201,
        )


# ---------------- OCR ----------------
class OCRView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        try:
            serializer = ImageUploadSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(serializer.errors, status=400)

            image = serializer.validated_data["image"]
            expected_script = serializer.validated_data.get("expected_script", "")
            client_text = (serializer.validated_data.get("extracted_text") or "").strip()
            client_script = (serializer.validated_data.get("script") or "").strip()

            normalized_expected = expected_script.strip().lower()
            trust_client_ocr = normalized_expected in {"english", "latin", "hindi", "devanagari"}

            text = client_text if trust_client_ocr else ""
            script = client_script if trust_client_ocr else ""
            ocr_provider = "client_hint" if text else ""

            use_paddle_ocr = normalized_expected in {"english", "latin", "hindi", "devanagari"}

            if not text and use_paddle_ocr:
                _rewind_upload(image)
                text = extract_text_with_paddle_ocr(image, expected_script=expected_script)
                if text:
                    ocr_provider = "paddle_ocr"
            if normalized_expected in {"english", "latin"}:
                refined = _best_latin_line(text)
                if refined:
                    text = refined
            if not text:
                _rewind_upload(image)
                text = extract_text_with_google_vision(image, expected_script=expected_script)
                if text:
                    ocr_provider = "google_vision"
            if not text:
                _rewind_upload(image)
                text = extract_text(image, expected_script=expected_script)
                if text:
                    ocr_provider = "local_fallback"
            if normalized_expected in {"english", "latin"}:
                refined = _best_latin_line(text)
                if refined:
                    text = refined
            if normalized_expected in {"", "auto"} and (
                _is_low_quality_ocr_text(text)
                or ((script or "").strip().lower() != "latin" and _visible_text_length(text) <= 12)
            ):
                _rewind_upload(image)
                english_rescue = extract_text(image, expected_script="English")
                refined = _best_latin_line(english_rescue)
                if refined and (
                    not _is_low_quality_ocr_text(refined)
                    or _latin_char_count(refined) >= 3
                ):
                    text = refined
                    script = "Latin"
                    ocr_provider = "english_line_rescue"
            if not text and normalized_expected in {"", "auto", "gujarati"}:
                _rewind_upload(image)
                gujarati_last_rescue = extract_text(image, expected_script="Gujarati")
                if gujarati_last_rescue:
                    text = _normalize_banner_text(
                        gujarati_last_rescue,
                        "Gujarati",
                        "Gujarati",
                    )
                    script = "Gujarati"
                    ocr_provider = "gujarati_last_rescue"
            if not text and normalized_expected in {"", "auto", "english", "latin"}:
                _rewind_upload(image)
                english_last_rescue = extract_text(image, expected_script="English")
                refined = _best_latin_line(english_last_rescue) or english_last_rescue
                if refined:
                    text = refined
                    script = "Latin"
                    ocr_provider = "english_last_rescue"
            if not text:
                return Response(
                    {"message": "No clear text detected. Try a tighter crop or choose Gujarati/English hint before uploading."},
                    status=400
                )

            if not script:
                script, confidence = detect_script(text)
            else:
                _, confidence = detect_script(text)

            if _should_try_gujarati_rescue(text, script, expected_script):
                _rewind_upload(image)
                gujarati_rescue = extract_text(image, expected_script="Gujarati")
                normalized_rescue = _normalize_banner_text(
                    gujarati_rescue,
                    "Gujarati",
                    "Gujarati",
                )
                rescue_script, rescue_confidence = detect_script(normalized_rescue)
                if normalized_rescue and _gujarati_char_count(normalized_rescue) >= 2:
                    text = normalized_rescue
                    script = rescue_script
                    confidence = rescue_confidence
                    ocr_provider = "gujarati_rescue"

            normalized_text = _normalize_banner_text(text, expected_script, script)
            if normalized_text and normalized_text != text:
                text = normalized_text
                script, confidence = detect_script(text)

            ScanHistory.objects.create(
                user=request.user,
                image=image,
                extracted_text=text,
                script=script,
                confidence=confidence,
            )

            return Response({
                "status": "success",
                "extracted_text": text,
                "script": script,
                "confidence": confidence,
                "ocr_provider": ocr_provider or (
                    "paddle_ocr"
                    if is_paddle_ocr_available()
                    else ("google_vision" if is_google_vision_available() else "local_fallback")
                ),
            })
        except Exception as exc:
            return Response(
                {"message": f"OCR processing error: {exc}"},
                status=500,
            )


# ---------------- TRANSLITERATE ----------------
class TransliterateView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        text = request.data.get("text")
        source = request.data.get("source")
        target = request.data.get("target")

        if not text or not source or not target:
            return Response(
                {"error": "text, source and target required"},
                status=400
            )

        try:
            result = transliterate_text(text, source, target)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        except Exception:
            return Response({"error": "Transliteration failed"}, status=500)

        latest_scan = ScanHistory.objects.filter(
            user=request.user,
            extracted_text=text,
        ).order_by("-created_at").first()
        if latest_scan:
            latest_scan.transliteration = result
            latest_scan.save(update_fields=["transliteration"])

        return Response({
            "status": "success",
            "result": result
        })


# ---------------- HISTORY ----------------
class HistoryView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        scans = ScanHistory.objects.filter(
            user=request.user
        ).order_by("-created_at")[:10]

        data = [{
            "id": s.id,
            "script": s.script,
            "confidence": s.confidence,
            "extracted_text": s.extracted_text,
            "transliteration": s.transliteration,
            "created_at": s.created_at,
        } for s in scans]

        return Response({
            "status": "success",
            "history": data
        })


class ProfileView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        full_name = f"{request.user.first_name} {request.user.last_name}".strip()
        return Response({
            "status": "success",
            "profile": {
                "username": request.user.username,
                "full_name": full_name,
                "email": request.user.email,
                "joined_at": request.user.date_joined,
            },
        })


# ---------------- HEALTH ----------------
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ShabdSaar backend running"})
