"""Llamadas externas en la demo: bloqueadas por defecto (redes sociales, Microsoft, IA de pago, webs oficiales…).

Dos capas:
1. Red: con DEMO = True, cualquier petición HTTP saliente (requests / urllib3 / httpx) a un host que no esté en
   DEMO_HOSTS_PERMITIDOS lanza DemoBloqueado y queda en demo/logs/externos.log.
2. Código: en cada servicio externo, una guarda explícita que devuelve un resultado de demostración:
       from koralya_demo.externos import en_demo
       if en_demo():
           return {"id": "demo", "estado": "simulado"}
   La auditoría (auditar_externos.py) lista dónde hacen falta.
"""
import datetime
import logging
from urllib.parse import urlparse

from django.conf import settings

log = logging.getLogger("koralya_demo.externos")


class DemoBloqueado(RuntimeError):
    pass


def en_demo():
    return bool(getattr(settings, "DEMO", False))


def _permitido(url):
    host = (urlparse(url).hostname or "").lower()
    permitidos = {"localhost", "127.0.0.1", "::1"} | {h.lower() for h in getattr(settings, "DEMO_HOSTS_PERMITIDOS", [])}
    return host in permitidos or any(host.endswith("." + h) for h in permitidos if not h.replace(".", "").isdigit())


def _bloquear(url):
    if _permitido(url):
        return
    from .reinicio import demo_dir
    p = demo_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    with open(p / "externos.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} BLOQUEADO {url}\n")
    raise DemoBloqueado(f"Demo: llamada externa bloqueada a {urlparse(url).hostname} (añádela a DEMO_HOSTS_PERMITIDOS o pon una guarda en_demo())")


def activar():
    try:
        import requests.sessions
        original = requests.sessions.Session.request

        def request(self, method, url, *a, **k):
            _bloquear(url)
            return original(self, method, url, *a, **k)
        if not getattr(requests.sessions.Session.request, "_koralya_demo", False):
            request._koralya_demo = True
            requests.sessions.Session.request = request
    except ImportError:
        pass
    try:
        import httpx
        for cls in (httpx.Client, httpx.AsyncClient):
            orig = cls.send
            if getattr(orig, "_koralya_demo", False):
                continue

            def envoltura(orig):
                def send(self, request, *a, **k):
                    _bloquear(str(request.url))
                    return orig(self, request, *a, **k)
                send._koralya_demo = True
                return send
            cls.send = envoltura(orig)
    except ImportError:
        pass
    try:
        import urllib.request
        orig_open = urllib.request.OpenerDirector.open
        if not getattr(orig_open, "_koralya_demo", False):
            def open_(self, fullurl, *a, **k):
                _bloquear(fullurl if isinstance(fullurl, str) else fullurl.full_url)
                return orig_open(self, fullurl, *a, **k)
            open_._koralya_demo = True
            urllib.request.OpenerDirector.open = open_
    except Exception:
        pass
    global _activo
    _activo = True


_activo = False
