Google Cloud Vision OCR Setup

1. Create or select a Google Cloud project and enable the `Cloud Vision API`.
2. Create a service account with Vision access.
3. Download the service account JSON key.
4. Install the client library:

```powershell
python -m pip install google-cloud-vision
```

5. Set these environment variables before starting Django:

```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\your-service-account.json"
$env:GOOGLE_CLOUD_VISION_ENABLED="true"
```

Optional environment variables:

```powershell
$env:GOOGLE_CLOUD_VISION_USE_DOCUMENT_TEXT="true"
$env:GOOGLE_CLOUD_VISION_TIMEOUT="20"
```

Then start the backend:

```powershell
cd C:\Users\Dhruvi Jain\Desktop\shabd\backend
python manage.py runserver 0.0.0.0:8000
```

Notes:

- If Google Vision is not configured, the app falls back to the existing local OCR pipeline.
- `English`, `Hindi`, and `Gujarati` OCR hints are passed to Google Vision as language hints.
