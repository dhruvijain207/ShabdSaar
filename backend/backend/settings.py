import os
from pathlib import Path
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_flag(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}

SECRET_KEY = 'django-insecure-+%7q3fj@6(kfe7)daj))vddwz4kvah36ta%o%yr@&c2peyhag)'

DEBUG = True

ALLOWED_HOSTS = [
    "127.0.0.1",
    "localhost",
    "192.168.1.36",   # 👈 YOUR LAPTOP IP
    "*",
]

# -------------------------------------------------
# APPS
# -------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',

    'api',
]

# -------------------------------------------------
# MIDDLEWARE
# -------------------------------------------------
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'backend.urls'

# -------------------------------------------------
# TEMPLATES
# -------------------------------------------------
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'backend.wsgi.application'

# -------------------------------------------------
# DATABASE
# -------------------------------------------------
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'shabdsaar',
        'USER': 'root',
        'PASSWORD': 'Dhruvijain20',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}

# -------------------------------------------------
# AUTH / PASSWORD
# -------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# -------------------------------------------------
# LANGUAGE / TIME
# -------------------------------------------------
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# -------------------------------------------------
# STATIC / MEDIA
# -------------------------------------------------
STATIC_URL = 'static/'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# -------------------------------------------------
# 🔥 REST FRAMEWORK (CRITICAL FIX)
# -------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
}

# -------------------------------------------------
# 🔥 SIMPLE JWT (MATCHES FLUTTER)
# -------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# -------------------------------------------------
# CORS
# -------------------------------------------------
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# -------------------------------------------------
# GOOGLE CLOUD VISION OCR
# -------------------------------------------------
GOOGLE_CLOUD_VISION_ENABLED = _env_flag(
    "GOOGLE_CLOUD_VISION_ENABLED",
    default=bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")),
)
GOOGLE_CLOUD_VISION_USE_DOCUMENT_TEXT = _env_flag(
    "GOOGLE_CLOUD_VISION_USE_DOCUMENT_TEXT",
    default=True,
)
GOOGLE_CLOUD_VISION_TIMEOUT = int(os.environ.get("GOOGLE_CLOUD_VISION_TIMEOUT", "20"))
GOOGLE_CLOUD_VISION_API_ENDPOINT = os.environ.get("GOOGLE_CLOUD_VISION_API_ENDPOINT", "")

# -------------------------------------------------
# PADDLE OCR
# -------------------------------------------------
PADDLE_OCR_ENABLED = _env_flag("PADDLE_OCR_ENABLED", default=True)
PADDLE_OCR_CACHE_HOME = os.environ.get(
    "PADDLE_OCR_CACHE_HOME",
    str(BASE_DIR / ".paddle_runtime"),
)
PADDLE_OCR_MODEL_SOURCE = os.environ.get("PADDLE_OCR_MODEL_SOURCE", "")
