from django.core.management.base import BaseCommand

from koralya_demo import reinicio


class Command(BaseCommand):
    help = "Guarda el estado actual de la demo como instantáneo (al que vuelve « Réinitialiser »)."

    def handle(self, *args, **opts):
        p = reinicio.instantane()
        self.stdout.write(self.style.SUCCESS(f"Instantáneo guardado en {p}"))
