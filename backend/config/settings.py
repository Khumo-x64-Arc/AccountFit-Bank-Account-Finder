import os
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set DJANGO_SECRET_KEY when DJANGO_DEBUG=0.")
    # Local development: make a key once and keep it out of git.
    key_file = BASE_DIR / ".secret_key"
    if not key_file.exists():
        key_file.write_text(get_random_secret_key(), encoding="utf-8")
    SECRET_KEY = key_file.read_text(encoding="utf-8")

# The address people use to reach the app. PayFast sends payment notices to it, so it must be public to take payments.
# Render provides its own address. Set SITE_URL yourself for a custom domain.
SITE_URL = (os.environ.get("SITE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "http://localhost:8000").rstrip("/")


def listed(name, default=""):
    return [v.strip() for v in os.environ.get(name, default).split(",") if v.strip()]


ALLOWED_HOSTS = [*listed("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG else ""), *listed("RENDER_EXTERNAL_HOSTNAME"), urlsplit(SITE_URL).hostname]
CSRF_TRUSTED_ORIGINS = [*listed("DJANGO_TRUSTED_ORIGINS", "http://localhost:4200" if DEBUG else ""), SITE_URL]

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions",
    "django.contrib.messages", "whitenoise.runserver_nostatic", "django.contrib.staticfiles", "rest_framework", "banking",
]
MIDDLEWARE = [
    "banking.web.HealthCheck",
    "django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

# SQLite by default. Set DATABASE_URL=postgres://user:password@host/name for PostgreSQL.
DATABASES = {"default": dj_database_url.config(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60, conn_health_checks=True)}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "banking.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{n}"}
    for n in ("UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_THROTTLE_RATES": {"signin": "10/min", "preview": "60/min", "chat": "10/min"},
}

LANGUAGE_CODE = "en-za"
TIME_ZONE = "Africa/Johannesburg"
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)
# The built Angular app. `npm run build` in frontend/ writes here.
WEB_ROOT = BASE_DIR / "web"
if WEB_ROOT.exists():
    WHITENOISE_ROOT = WEB_ROOT
    # Angular puts a hash in these names, so browsers can keep them.
    WHITENOISE_IMMUTABLE_FILE_TEST = r"^/(?!static/).+-[\w-]{8}\.(js|css|woff2?)$"

# The header your host puts the caller's address in: CF-Connecting-IP on Render, X-Forwarded-For behind a tunnel.
# Leave it empty when nothing sits in front of the app.
CLIENT_IP_HEADER = os.environ.get("CLIENT_IP_HEADER", "")

# The paid plan
PLUS_PRICE = Decimal("100.00")  # rand a month
FREE_LIBRARY_LIMIT = 5
PAYFAST = {
    "merchant_id": os.environ.get("PAYFAST_MERCHANT_ID", ""),
    "merchant_key": os.environ.get("PAYFAST_MERCHANT_KEY", ""),
    "passphrase": os.environ.get("PAYFAST_PASSPHRASE", ""),
    "sandbox": os.environ.get("PAYFAST_SANDBOX", "1") == "1",
}

# The chat agents. Get a key at https://console.groq.com/keys. Without one, the chat says it's switched off.
# If Groq retires a model, change it here: https://console.groq.com/docs/deprecations
GROQ = {
    "key": os.environ.get("GROQ_API_KEY", ""),
    "chat_model": os.environ.get("GROQ_CHAT_MODEL") or "openai/gpt-oss-120b",
    "guard_model": os.environ.get("GROQ_GUARD_MODEL") or "openai/gpt-oss-safeguard-20b",
    "helper_models": listed("GROQ_HELPER_MODELS") or ["openai/gpt-oss-20b", "openai/gpt-oss-120b"],
    "mixture": os.environ.get("GROQ_MIXTURE", "1") == "1",  # two helper agents review each result. 0 is faster and cheaper
}
CHAT_MAX_LENGTH = 1000  # characters in one message
CHAT_DAILY_LIMIT = 40  # messages a person can send in a day

# Who runs the service. Shown in the privacy notice, and required before going live.
OPERATOR = {
    "name": os.environ.get("OPERATOR_NAME", ""),
    "address": os.environ.get("OPERATOR_ADDRESS", ""),
    "email": os.environ.get("OPERATOR_EMAIL", ""),
    "information_officer": os.environ.get("OPERATOR_INFORMATION_OFFICER", ""),
    "hosting": os.environ.get("OPERATOR_HOSTING", ""),
}
PRIVACY_VERSION = "2026-12-24.2"  # change this whenever the notice changes
if not DEBUG and not all(OPERATOR.values()):
    raise ImproperlyConfigured("Fill in every OPERATOR_ setting before going live. The privacy notice needs them.")

SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Lax"
if not DEBUG:
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "1") == "1"
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
