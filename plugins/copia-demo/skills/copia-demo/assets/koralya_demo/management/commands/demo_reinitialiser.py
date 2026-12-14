from django.core.management.base import BaseCommand

from koralya_demo import reinicio


class Command(BaseCommand):
    help = "Deja la demo como en el instantáneo (base y ficheros)."

    def handle(self, *args, **opts):
        reinicio.reinitialiser()
        self.stdout.write(self.style.SUCCESS("Demo reinicializada"))
