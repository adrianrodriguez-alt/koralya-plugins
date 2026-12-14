"""Banda « DÉMO » inyectada en cada página HTML de la demo, sin tocar las plantillas del proyecto.

settings_demo.py: MIDDLEWARE += ["koralya_demo.middleware.BandaDemoMiddleware"]
La banda (#koralya-demo-bande) es una pastilla abajo a la izquierda: « DÉMO · données fictives », ↺ Réinitialiser
y ✉ e-mails. Para grabar vídeos o capturas, ocúltala con el selector #koralya-demo-bande.
"""
from django.conf import settings
from django.middleware.csrf import get_token
from django.template.loader import render_to_string

from .correo import destino


class BandaDemoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not getattr(settings, "DEMO", False) or getattr(response, "streaming", False) or response.status_code != 200:
            return response
        if "text/html" not in response.get("Content-Type", "") or request.path.startswith("/__demo__/"):
            return response
        if getattr(request, "headers", {}).get("x-requested-with") == "XMLHttpRequest":
            return response
        contenido = response.content
        cierre = contenido.rfind(b"</body>")
        if cierre < 0:
            return response
        html = render_to_string("koralya_demo/bande.html", {
            "csrf": get_token(request), "destino": destino(), "testers": getattr(settings, "DEMO_TESTERS", []),
            "texto": getattr(settings, "DEMO_TEXTO_BANDA", "DÉMO · données fictives"),
            "puede_reiniciar": request.user.is_authenticated if hasattr(request, "user") else False,
            "volver": request.get_full_path(),
        }).encode(response.charset or "utf-8")
        response.content = contenido[:cierre] + html + contenido[cierre:]
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(response.content))
        return response
