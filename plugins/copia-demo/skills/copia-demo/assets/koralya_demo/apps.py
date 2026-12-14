from django.apps import AppConfig


class KoralyaDemoConfig(AppConfig):
    name = "koralya_demo"
    verbose_name = "Copia de demostración"

    def ready(self):
        from django.conf import settings
        if getattr(settings, "DEMO", False):
            from . import externos
            externos.activar()   # bloquea las llamadas HTTP salientes no permitidas
