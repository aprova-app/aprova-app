from __future__ import annotations

from datetime import timedelta
import os
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

environ.Env.read_env(BASE_DIR / ".env")


def _get_env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _get_env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def _get_env_list(name: str, default: str = "") -> list[str]:
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


DJANGO_SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
POSTGRES_DB=os.getenv("POSTGRES_DB")
POSTGRES_USER=os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD=os.getenv("POSTGRES_PASSWORD")
POSTGRES_PORT=os.getenv("POSTGRES_PORT")
SECRET_KEY = DJANGO_SECRET_KEY or "dev-only-change-me-not-for-production-use"
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() == "true"
# Indica se o site e servido em HTTPS (direto ou por um proxy com TLS). Controla cookies
# Secure, redirecionamento e HSTS. Em HTTP puro (ex.: tactify.com.br -> 127.0.0.1) use False.
USE_HTTPS = _get_env_bool("DJANGO_USE_HTTPS", not DEBUG)

if DEBUG:
    ALLOWED_HOSTS = ["*"]
else:
    if not DJANGO_SECRET_KEY:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY must be set in production. Do not use the default development secret."
        )
    if len(DJANGO_SECRET_KEY.encode("utf-8")) < 32:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must contain at least 32 bytes in production.")
    hosts = os.getenv("DJANGO_ALLOWED_HOSTS", "")
    if not hosts or hosts.strip() == "*":
        raise ImproperlyConfigured(
            "DJANGO_ALLOWED_HOSTS must be set to explicit hosts when DEBUG=False."
        )
    ALLOWED_HOSTS = [host.strip() for host in hosts.split(",") if host.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "apps.enem",
    "apps.usuarios",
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

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", POSTGRES_DB),
        "USER": os.getenv("POSTGRES_USER", POSTGRES_USER),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", POSTGRES_PASSWORD),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", POSTGRES_PORT),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "usuarios.Usuario"

# Mock de redacao fica desabilitado ate ser escolhido no ambiente local.
ESSAY_REPOSITORY_MODE = os.getenv("ESSAY_REPOSITORY_MODE", "disabled").strip().lower()
ESSAY_AI_ENABLED = os.getenv("ESSAY_AI_ENABLED", "false").lower() == "true"
ESSAY_AI_ADULT_DEMO = os.getenv("ESSAY_AI_ADULT_DEMO", "false").lower() == "true"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ESSAY_AI_MODEL = os.getenv("ESSAY_AI_MODEL", "gemini-3.5-flash-lite")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.usuarios.authentication.CookieJWTAuthentication",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "login": "5/min",
        "registro": "3/min",
    },
}

JWT_SIGNING_KEY = os.getenv("SIMPLE_JWT_SIGNING_KEY") or SECRET_KEY
if not DEBUG and len(JWT_SIGNING_KEY.encode("utf-8")) < 32:
    raise ImproperlyConfigured("SIMPLE_JWT_SIGNING_KEY must contain at least 32 bytes in production.")

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": JWT_SIGNING_KEY,
}

# Tokens de autenticação são mantidos somente em cookies HttpOnly.
AUTH_COOKIE_ACCESS = "access_token"
AUTH_COOKIE_REFRESH = "refresh_token"
AUTH_COOKIE_ACCESS_MAX_AGE = 60 * 15
AUTH_COOKIE_REFRESH_MAX_AGE = 60 * 60 * 24 * 7
AUTH_COOKIE_ACCESS_PATH = "/api/"
AUTH_COOKIE_REFRESH_PATH = "/api/usuarios/"
AUTH_COOKIE_DOMAIN = os.getenv("AUTH_COOKIE_DOMAIN", None)
AUTH_COOKIE_SECURE = _get_env_bool("AUTH_COOKIE_SECURE", USE_HTTPS)
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "Lax")

EMAIL_BACKEND = os.getenv("EMAIL_BACKEND") or (
    "django.core.mail.backends.console.EmailBackend" if DEBUG else "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = os.getenv("EMAIL_HOST") or "localhost"
EMAIL_PORT = _get_env_int("EMAIL_PORT", 587)
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER") or ""
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD") or ""
EMAIL_USE_TLS = (os.getenv("EMAIL_USE_TLS") or ("True" if not DEBUG else "False")).lower() in {"1", "true", "yes", "on"}
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or "AprovaApp <noreply@aprovaapp.local>"

FRONTEND_URLS = os.getenv(
    "FRONTEND_URLS",
    os.getenv("FRONTEND_URL", "http://localhost:5173,http://localhost:12000"),
)
CORS_ALLOWED_ORIGINS = _get_env_list("FRONTEND_URLS", FRONTEND_URLS)
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = _get_env_list("CSRF_TRUSTED_ORIGINS", FRONTEND_URLS)
CSRF_COOKIE_DOMAIN = os.getenv("CSRF_COOKIE_DOMAIN", None)
SESSION_COOKIE_DOMAIN = os.getenv("SESSION_COOKIE_DOMAIN", None)
CSRF_COOKIE_SECURE = _get_env_bool("CSRF_COOKIE_SECURE", USE_HTTPS)
CSRF_COOKIE_SAMESITE = os.getenv("CSRF_COOKIE_SAMESITE", "Lax")
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_SECURE = _get_env_bool("SESSION_COOKIE_SECURE", USE_HTTPS)
SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
SECURE_SSL_REDIRECT = _get_env_bool("DJANGO_SECURE_SSL_REDIRECT", USE_HTTPS)
# O healthcheck do container acessa http://localhost:8000 direto, sem passar pelo nginx.
SECURE_REDIRECT_EXEMPT = [r"^api/usuarios/csrf/$"]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True
SECURE_HSTS_SECONDS = 31536000 if USE_HTTPS else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = USE_HTTPS
SECURE_HSTS_PRELOAD = USE_HTTPS
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

ENEM_API_BASE_URL = os.getenv("ENEM_API_BASE_URL", "https://api.enem.dev/v1")
ENEM_API_TIMEOUT_SECONDS = float(os.getenv("ENEM_API_TIMEOUT_SECONDS", "10"))
ENEM_API_PAGE_SIZE = int(os.getenv("ENEM_API_PAGE_SIZE", "100"))

SIMULADO_PONTOS_POR_ACERTO = {
    1: int(os.getenv("SIMULADO_PONTOS_FACIL", "10")),
    2: int(os.getenv("SIMULADO_PONTOS_MEDIO", "20")),
    3: int(os.getenv("SIMULADO_PONTOS_DIFICIL", "30")),
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {
            "format": "[{levelname}] {asctime} {name}: {message}",
            "style": "{",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
        }
    },
    "loggers": {
        "apps.enem": {
            "handlers": ["console"],
            "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        }
    },
}
