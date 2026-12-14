from django.conf import settings
from django.contrib import messages
from django.http import HttpResponseForbidden, HttpResponseNotFound, JsonResponse
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import correo, reinicio


def _volver(request):
    n = request.POST.get("next") or "/"
    return n if url_has_allowed_host_and_scheme(n, allowed_hosts={request.get_host()}) else "/"


def _guardia(request):
    if not getattr(settings, "DEMO", False):
        return HttpResponseNotFound()
    if not request.user.is_authenticated:
        return HttpResponseForbidden("Connectez-vous à la démo.")
    if getattr(settings, "DEMO_REINICIO_SOLO_STAFF", False) and not request.user.is_staff:
        return HttpResponseForbidden()
    return None


@require_POST
def reinitialiser(request):
    if (r := _guardia(request)):
        return r
    reinicio.reinitialiser()
    try:
        messages.success(request, "Démo réinitialisée : tout est revenu comme au début.")
    except Exception:
        pass
    # la sesión era de la base anterior: puede haber que volver a entrar
    return redirect(_volver(request))


@require_POST
def emails(request):
    if (r := _guardia(request)):
        return r
    correo.elegir(request.POST.get("destino", "nadie"))
    return redirect(_volver(request))


def estado(request):
    """Para los scripts: ¿es una demo?, ¿hay instantáneo?, ¿a quién van los correos?"""
    if not getattr(settings, "DEMO", False):
        return HttpResponseNotFound()
    ins = reinicio.demo_dir() / "instantane" / "fecha.txt"
    return JsonResponse({"demo": True, "instantane": ins.read_text(encoding="utf-8") if ins.exists() else None,
                         "correos": correo.destino()})
