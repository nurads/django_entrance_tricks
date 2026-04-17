import os
from datetime import timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlparse

from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

load_dotenv(".env", override=True)

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", get_random_secret_key())
DEBUG = os.getenv("DJANGO_DEBUG", False) == "True"

_allowed_hosts_raw = os.getenv("DJANGO_ALLOWED_HOSTS", "*").strip()
if not _allowed_hosts_raw or _allowed_hosts_raw == "*":
    ALLOWED_HOSTS = ["*"]
else:
    ALLOWED_HOSTS = [h.strip() for h in _allowed_hosts_raw.split(",") if h.strip()]

# Application definition

CORS_ALLOWED_ORIGINS = os.getenv(
    "DJANGO_CORS_ALLOWED_ORIGINS", "http://localhost:3000"
).split(",")

AUTH_USER_MODEL = "account.User"

INSTALLED_APPS = [
    "admin_interface",
    "colorfield",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    "corsheaders",
    "auth",
    "app",
    "bot",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

X_FRAME_OPTIONS = "SAMEORIGIN"
ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.app"
ASGI_APPLICATION = "core.asgi.app"

BOT_TOKEN = os.getenv("DJANGO_BOT_TOKEN")
BOT_WEBHOOK_URL = os.getenv("DJANGO_BOT_WEBHOOK_URL")

postgres_url = urlparse(os.getenv("DJANGO_POSTGRES_URL") or "")

_pg_options: dict[str, Any] = dict(parse_qsl(postgres_url.query))
_pg_options.setdefault("connect_timeout", "5")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": postgres_url.path[1:],
        "USER": postgres_url.username,
        "PASSWORD": postgres_url.password,
        "HOST": postgres_url.hostname,
        "PORT": postgres_url.port,
        # PgBouncer transaction pool: no persistent Django ↔ pooler sessions.
        "CONN_MAX_AGE": 0,
        "CONN_HEALTH_CHECKS": False,
        "DISABLE_SERVER_SIDE_CURSORS": True,
        "OPTIONS": _pg_options,
    },
    "dev": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    },
}


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


STATIC_URL = os.getenv("DJANGO_STATIC_URL", "static/")
STATIC_ROOT = os.getenv("DJANGO_STATIC_ROOT", "static")
MEDIA_URL = os.getenv("DJANGO_MEDIA_URL", "media/")
MEDIA_ROOT = os.getenv("DJANGO_MEDIA_ROOT", "medias")

# Media storage — BunnyCDN Edge Storage when DJANGO_BUNNY_STORAGE_ZONE is set,
# local FileSystemStorage otherwise (dev / Docker without CDN).
#
# Required env vars for BunnyCDN:
#   DJANGO_BUNNY_STORAGE_ZONE  — storage zone name (shown as FTP username)
#   DJANGO_BUNNY_API_KEY       — storage zone FTP/API password
#   DJANGO_BUNNY_BASE_URL      — pull-zone CDN URL, e.g. https://entrance-tricks.b-cdn.net/
#
# Optional:
#   DJANGO_BUNNY_REGION        — de | ny | la | sg | se | br | jh | syd  (default: de)
_bunny_zone = os.getenv("DJANGO_BUNNY_STORAGE_ZONE")

STORAGES = {
    "default": (
        {
            "BACKEND": "core.bunny_storage.BunnyStorage",
            "OPTIONS": {
                "storage_zone": _bunny_zone,
                "api_key": os.getenv("DJANGO_BUNNY_API_KEY"),
                "region": os.getenv("DJANGO_BUNNY_REGION", "de"),
                "base_url": os.getenv("DJANGO_BUNNY_BASE_URL", MEDIA_URL),
            },
        }
        if _bunny_zone
        else {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        }
    ),
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "COERCE_DECIMAL_TO_STRING": False,
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.BasicAuthentication",
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

CSRF_TRUSTED_ORIGINS = [
    "https://entrancetricks.com",
    "https://www.entrancetricks.com",
    "https://api.entrancetricks.com",
    "https://admin.entrancetricks.com",
    "http://localhost:8000",
    *os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "http://localhost:3000").split(","),
]

# Trust proxy headers for HTTPS detection (required for ASGI behind reverse proxy)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

EMAIL_USE_SSL = True
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("DJANGO_EMAIL_HOST")
EMAIL_PORT = os.getenv("DJANGO_EMAIL_PORT")
EMAIL_HOST_USER = os.getenv("DJANGO_EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = os.getenv("DJANGO_EMAIL_HOST_PASSWORD")

ADMIN = ("Murad", "nuradhussen082@gmail.com")

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_BACKEND_URL = os.getenv("CELERY_BACKEND_URL", "redis://localhost:6379/0")

# Redis Cache Configuration
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("DJANGO_REDIS_URL", "redis://localhost:6379/1"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "CONNECTION_POOL_KWARGS": {"max_connections": 50},
            "SOCKET_CONNECT_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
            "IGNORE_EXCEPTIONS": True,
        },
        "KEY_PREFIX": "django_entrance",
        "TIMEOUT": 300,  # 5 minutes default
    }
}

# Cache time settings (in seconds)
CACHE_TTL = {
    "default": 60 * 5,  # 5 minutes
    "questions_per_exam": 60 * 30,  # 30 minutes
    "exams_per_grade": 60 * 15,  # 15 minutes
    "subjects": 60 * 60,  # 1 hour
    "packages": 60 * 30,  # 30 minutes
    "leaderboard": 60 * 5,  # 5 minutes
}


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=90),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=90),
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "VERIFYING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
}


SPECTACULAR_SETTINGS = {
    "TITLE": "API Documentation",
    "DESCRIPTION": "Description of documentation",
    "VERSION": "0.0.1",
    "SERVE_INCLUDE_SCHEMA": True,
    # OTHER SETTINGS
    "SWAGGER_UI_DIST": "SIDECAR",  # shorthand to use the sidecar instead
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
}


AUTHENTICATION_BACKENDS = [
    "auth.backends.PhoneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Admin Interface Settings
ADMIN_INTERFACE = {
    "SHOW_TOTAL_RESULTS_COUNT": True,
    "SHOW_FULL_RESULT_COUNT": True,
    "SHOW_RELATED_OBJECT_BADGES": True,
}

COIN_TO_BIRR_RATE = int(os.getenv("DJANGO_COIN_TO_BIRR_RATE", 25))
MIN_REDEEM_COINS = int(os.getenv("DJANGO_MIN_REDEEM_COINS", 100))
