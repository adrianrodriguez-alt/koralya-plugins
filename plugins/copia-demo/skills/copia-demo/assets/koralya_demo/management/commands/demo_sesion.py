from django.conf import settings
from django.contrib.auth import get_user_model
from importlib import import_module
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ("Crea una sesión de un usuario de la DEMO sin contraseña e imprime su clave (para Playwright: cookie "
            "settings.SESSION_COOKIE_NAME). Solo con los settings de la demo.")

    def add_arguments(self, p):
        p.add_argument("usuario", help="username (o email) de un usuario ficticio de la demo")
        p.add_argument("--fichero", help="escribe la clave aquí en vez de imprimirla")

    def handle(self, usuario, fichero=None, **opts):
        if not getattr(settings, "DEMO", False):
            raise CommandError("Solo en la demo (DEMO = True).")
        U = get_user_model()
        campo = U.USERNAME_FIELD
        try:
            u = U.objects.get(**{campo: usuario})
        except U.DoesNotExist:
            u = U.objects.filter(email=usuario).first()
            if not u:
                raise CommandError(f"No existe {usuario} en la demo")
        s = import_module(settings.SESSION_ENGINE).SessionStore()   # el motor de la demo (cookie firmada)
        s["_auth_user_id"] = str(u.pk)
        s["_auth_user_backend"] = settings.AUTHENTICATION_BACKENDS[0] if getattr(settings, "AUTHENTICATION_BACKENDS", None) else "django.contrib.auth.backends.ModelBackend"
        s["_auth_user_hash"] = u.get_session_auth_hash()
        s.create()
        if not s.session_key:   # cookie firmada: la clave (el propio contenido firmado) sale al guardar
            s.save()
        if fichero:
            with open(fichero, "w", encoding="utf-8") as f:
                f.write(s.session_key)
            self.stdout.write(f"Clave escrita en {fichero} · cookie « {settings.SESSION_COOKIE_NAME} »")
        else:
            self.stdout.write(s.session_key)
