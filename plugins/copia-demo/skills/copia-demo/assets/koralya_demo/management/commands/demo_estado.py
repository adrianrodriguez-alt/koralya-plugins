from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from koralya_demo import correo, reinicio


class Command(BaseCommand):
    help = "Comprueba que estos settings son los de la demo y que todo está en su sitio."

    def handle(self, *args, **opts):
        ok = True

        def linea(cond, txt):
            nonlocal ok
            ok &= bool(cond)
            self.stdout.write(("ok  " if cond else "KO  ") + txt)
        db = settings.DATABASES["default"]
        linea(getattr(settings, "DEMO", False), "DEMO = True")
        linea("demo" in str(db.get("NAME", "")).lower(), f"base de la demo: {db.get('NAME')}")
        linea("demo" in str(settings.MEDIA_ROOT).lower(), f"media de la demo: {settings.MEDIA_ROOT}")
        linea("demo" in settings.SESSION_COOKIE_NAME.lower(), f"cookie de sesión propia: {settings.SESSION_COOKIE_NAME}")
        linea(settings.EMAIL_BACKEND == "koralya_demo.correo.DemoRedirectionBackend", f"correos desviados: {settings.EMAIL_BACKEND}")
        linea("koralya_demo.middleware.BandaDemoMiddleware" in settings.MIDDLEWARE, "banda « DÉMO » activa")
        from koralya_demo import externos
        linea(getattr(externos, "_activo", False), "llamadas externas bloqueadas (salvo DEMO_HOSTS_PERMITIDOS)")
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        pend = MigrationExecutor(connection).migration_plan(MigrationExecutor(connection).loader.graph.leaf_nodes())
        linea(not pend, "migraciones al día" if not pend else f"faltan {len(pend)} migraciones: migrate --settings=… y rehacer el instantáneo")
        ins = reinicio.demo_dir() / "instantane"
        linea(ins.exists(), f"instantáneo: {ins} " + ((ins / 'fecha.txt').read_text(encoding='utf-8') if (ins / 'fecha.txt').exists() else "(no existe)"))
        self.stdout.write(f"    correos de la demo -> {correo.destino()} · testers: {getattr(settings, 'DEMO_TESTERS', [])}")
        self.stdout.write(f"    hosts externos permitidos: {getattr(settings, 'DEMO_HOSTS_PERMITIDOS', [])}")
        log = Path(reinicio.demo_dir()) / "logs" / "externos.log"
        if log.exists():
            self.stdout.write(f"    llamadas externas bloqueadas: {sum(1 for _ in open(log, encoding='utf-8'))} (ver {log})")
        self.stdout.write(self.style.SUCCESS("DEMO OK") if ok else self.style.ERROR("DEMO INCOMPLETA"))
