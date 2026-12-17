import mimetypes
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# .env wins over values left in the terminal. A stray DEBUG there used to turn off the CSS.
load_dotenv(BASE_DIR / ".env", override=True)

DEBUG = os.getenv("DEBUG", "False") == "True"
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Set SECRET_KEY in the .env file.")
    SECRET_KEY = "local-development-only"
ALLOWED_HOSTS = [h for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h]

INSTALLED_APPS = [
    "config.admin.OfficeAdminConfig",  # Django's admin with the owner's dashboard
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "website",
    "bookings",
    "office",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "bookings.context_processors.business",
                "website.context_processors.links",
            ],
        },
    },
]

# SQLite while building. Phase 7 adds PostgreSQL for the live server.
# IMMEDIATE makes SQLite lock at the start of a transaction, so two bookings cannot take the last place.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-au"
TIME_ZONE = "Australia/Sydney"
USE_TZ = True

# Emails go through Gmail once both lines are in .env. Until then they are printed in the terminal.
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "").replace(" ", "")
if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    DEFAULT_FROM_EMAIL = f"Nep-Axis Cleaning Service <{EMAIL_HOST_USER}>"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = "Nep-Axis Cleaning Service <no-reply@nepaxis.example>"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
# Start of the links inside emails. Set it to the real address on the live server.
SITE_URL = (os.getenv("SITE_URL") or "http://127.0.0.1:8000").rstrip("/")

# Booking requests allowed per hour from one internet connection.
BOOKINGS_PER_HOUR = 5
# Set to True only when the live site runs behind a proxy such as Nginx that sets X-Forwarded-For.
BEHIND_PROXY = os.getenv("BEHIND_PROXY", "False") == "True"

LOGIN_URL = "office_login"
LOGIN_REDIRECT_URL = "office_home"
LOGOUT_REDIRECT_URL = "office_login"

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "config.storage.VersionedStaticFilesStorage"},
}
STATIC_ROOT = BASE_DIR / "staticfiles"
# Serve files straight from static/, even with DEBUG off and before collectstatic has run.
WHITENOISE_USE_FINDERS = True
# Photos uploaded in the admin. Django serves them only with DEBUG on. On the live server Nginx must serve /media/.
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
# Some Windows computers report the wrong type for these files.
mimetypes.add_type("text/css", ".css", True)
mimetypes.add_type("text/javascript", ".js", True)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
