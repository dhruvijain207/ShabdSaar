## PaddleOCR Setup

This project now uses `PaddleOCR` as the free primary OCR provider when the
backend can load it successfully.

### Install

On this machine, the working install sequence was:

```powershell
python -m pip install paddlepaddle==3.0.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
python -m pip install paddlex==3.4.2 paddleocr==3.4.0 --no-deps
python -m pip install aistudio-sdk chardet colorlog filelock huggingface-hub modelscope pydantic typing-extensions
```

### Runtime behavior

- Models are cached inside `backend/.paddle_runtime` by default.
- The backend forces Paddle cache paths into the project workspace so Windows
  permission issues around `%USERPROFILE%\\.cache\\paddle` do not block startup.
- `PaddleOCR` is tried before Google Vision and the legacy local OCR fallback.

### Current language strategy

- `English` hint: PaddleOCR `en`
- `Hindi` hint: PaddleOCR `hi` / Devanagari
- `Auto` hint: scored choice between Paddle `en` and Paddle `hi`
- `Gujarati` hint: falls back to the existing local OCR path because the current
  PaddleOCR package in this setup does not expose a native Gujarati OCR model

### Optional environment flags

```powershell
$env:PADDLE_OCR_ENABLED="true"
$env:PADDLE_OCR_CACHE_HOME="C:\\path\\to\\cache"
$env:PADDLE_OCR_MODEL_SOURCE="huggingface"
```

If Paddle model download fails on first use, keep internet enabled for the
backend once so the models can be cached locally.
