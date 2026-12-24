import mimetypes
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# .env wins over values left in the terminal. A stray DEBUG there used to turn off the CSS.
load_dotenv(BASE_DIR / ".env", override=True)

DEBUG = os.getenv("DEBUG", "False") == "True"
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    # This key is in the code for everyone to see, so it may only be used on this computer.
    if not DEBUG or not set(ALLOWED_HOSTS) <= {"127.0.0.1", "localhost", "[::1]"}:
        raise ImproperlyConfigured("Set SECRET_KEY in the .env file.")
    SECRET_KEY = "local-development-only"

# True on the real live site. With DEBUG=False it is on unless .env says LIVE_SITE=False,
# which is for running with DEBUG off on this computer, on plain http://127.0.0.1.
LIVE_SITE = not DEBUG and os.getenv("LIVE_SITE", "True") != "False"
# HTTPS only on the live site.
SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = LIVE_SITE
# How long browsers remember to use HTTPS only. Start small. Raise it (31536000 is a year) once HTTPS works well.
SECURE_HSTS_SECONDS = int(os.getenv("HSTS_SECONDS") or 3600) if LIVE_SITE else 0
# Staff are logged out after 12 hours, so a lost phone does not stay logged in for long.
SESSION_COOKIE_AGE = 12 * 60 * 60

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
    "config.security.ContentSecurityPolicyMiddleware",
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

# SQLite here and on the live server (PythonAnywhere free plan, which has no PostgreSQL).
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

# Emails go through Gmail once both lines are in .env. Until then they are printed in the terminal on this computer.
# On the live site they are not printed, because server logs must not hold customer details. Staff see them as failed.
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "").replace(" ", "")
if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    DEFAULT_FROM_EMAIL = f"Nep-Axis Cleaning Service <{EMAIL_HOST_USER}>"
elif not LIVE_SITE:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = "Nep-Axis Cleaning Service <no-reply@nepaxis.example>"
else:
    EMAIL_BACKEND = "bookings.mail.NotSetUpBackend"
    DEFAULT_FROM_EMAIL = "Nep-Axis Cleaning Service <no-reply@nepaxis.example>"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
# Start of the links inside emails. Set it to the real address on the live server.
SITE_URL = (os.getenv("SITE_URL") or "http://127.0.0.1:8000").rstrip("/")

# Booking requests allowed per hour from one internet connection.
BOOKINGS_PER_HOUR = 5
# Wrong passwords allowed from one internet connection, then how many seconds it must wait.
WRONG_PASSWORDS_ALLOWED = 5
WRONG_PASSWORD_WAIT = 15 * 60
# Set to True only when the live site runs behind a proxy such as Nginx that sets X-Forwarded-For.
BEHIND_PROXY = os.getenv("BEHIND_PROXY", "False") == "True"
if BEHIND_PROXY:
    # Nginx must set this header itself (proxy_set_header X-Forwarded-Proto $scheme), or the HTTPS redirect loops.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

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
# On this computer, look at each file again every time. Otherwise a changed file arrives cut off, or the page hangs.
WHITENOISE_AUTOREFRESH = not LIVE_SITE
# Photos uploaded in the admin. Django serves them only with DEBUG on. On the live server Nginx must serve /media/.
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
# Some Windows computers report the wrong type for these files.
mimetypes.add_type("text/css", ".css", True)
mimetypes.add_type("text/javascript", ".js", True)

# The tests use plain http. Their own tests check the HTTPS settings above.
TEST_RUNNER = "config.test_runner.TestRunner"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
