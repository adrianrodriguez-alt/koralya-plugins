"""Settings de la COPIA DE DEMOSTRACIÓN de __PROYECTO__: datos ficticios, base y ficheros propios.
Producción no usa este fichero. Arranque: DJANGO_SETTINGS_MODULE=__SETTINGS_DEMO__
Lo genera la skill copia-demo (Koralya); ver references/arquitectura.md.
"""
from __SETTINGS_BASE__ import *  # noqa: F401,F403
from __SETTINGS_BASE__ import BASE_DIR, INSTALLED_APPS, MIDDLEWARE  # noqa: F401
from pathlib import Path

DEMO = True
DEMO_DIR = Path(BASE_DIR) / "demo"

# Base y ficheros de la demo: NUNCA los de producción
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": DEMO_DIR / "db_demo.sqlite3",
                         "OPTIONS": {"timeout": 20}}}
MEDIA_ROOT = str(DEMO_DIR / "media")

# Cookies propias: una sesión de la demo no vale en producción ni al revés
SESSION_COOKIE_NAME = "__SLUG___demo_session"
CSRF_COOKIE_NAME = "__SLUG___demo_csrftoken"
# Sesiones en cookie firmada: sobreviven a « Réinitialiser » (en base de datos se perderían con cada reinicio)
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"

ALLOWED_HOSTS = ["__HOST__", "localhost", "127.0.0.1"]
CSRF_TRUSTED_ORIGINS = ["https://__HOST__"]

INSTALLED_APPS = [*INSTALLED_APPS, "koralya_demo"]
MIDDLEWARE = [*MIDDLEWARE, "koralya_demo.middleware.BandaDemoMiddleware"]

# Correos: se envían de verdad, pero solo al tester elegido en la banda (✉ e-mails)
EMAIL_BACKEND = "koralya_demo.correo.DemoRedirectionBackend"
DEMO_EMAIL_REAL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
DEMO_TESTERS = __TESTERS__

# Llamadas externas: bloqueadas salvo estos hosts (añade solo lo imprescindible y sin datos reales)
DEMO_HOSTS_PERMITIDOS = []

# Nada de tareas programadas ni colas compartidas con producción
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_BROKER_URL = "memory://"
CRONJOBS = []

DEMO_TEXTO_BANDA = "DÉMO · données fictives"

LOGGING = {
    "version": 1, "disable_existing_loggers": False,
    "handlers": {"demo": {"class": "logging.FileHandler", "filename": str(DEMO_DIR / "logs" / "demo.log"), "encoding": "utf-8"}},
    "root": {"handlers": ["demo"], "level": "WARNING"},
}
(DEMO_DIR / "logs").mkdir(parents=True, exist_ok=True)
