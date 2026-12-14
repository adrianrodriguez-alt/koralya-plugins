"""En el urls.py del proyecto, SOLO para la demo:
    from django.conf import settings
    if getattr(settings, "DEMO", False):
        urlpatterns += [path("__demo__/", include("koralya_demo.urls"))]
"""
from django.urls import path

from . import views

urlpatterns = [
    path("reinitialiser/", views.reinitialiser, name="demo_reinitialiser"),
    path("emails/", views.emails, name="demo_emails"),
    path("estado/", views.estado, name="demo_estado"),
]
