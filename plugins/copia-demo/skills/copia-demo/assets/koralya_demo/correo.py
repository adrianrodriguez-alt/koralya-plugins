"""Correos de la demo: se envían de verdad, pero SOLO a los testers elegidos, nunca a los destinatarios reales.

settings_demo.py:
    EMAIL_BACKEND = "koralya_demo.correo.DemoRedirectionBackend"
    DEMO_EMAIL_REAL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"   # el de producción
    DEMO_TESTERS = ["tester@koralya.es"]                          # quién puede recibirlos

demo/mail_choix.json = {"destino": "tester@koralya.es"}  (o "nadie": no sale nada, se guarda en demo/correos/)
El asunto lleva « [DÉMO → destinatario original] » para saber a quién habría llegado.
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.mail import get_connection
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.backends.filebased import EmailBackend as FileBackend

from .reinicio import demo_dir


def destino():
    p = demo_dir() / "mail_choix.json"
    testers = list(getattr(settings, "DEMO_TESTERS", []))
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8")).get("destino", "nadie")
        if d == "nadie" or d in testers:
            return d
    return "nadie"


def elegir(d):
    if d != "nadie" and d not in getattr(settings, "DEMO_TESTERS", []):
        raise ValueError("Solo se puede elegir a un tester de DEMO_TESTERS")
    (demo_dir() / "mail_choix.json").write_text(json.dumps({"destino": d}), encoding="utf-8")


class DemoRedirectionBackend(BaseEmailBackend):
    def send_messages(self, messages):
        d = destino()
        if d == "nadie":
            carpeta = demo_dir() / "correos"
            carpeta.mkdir(parents=True, exist_ok=True)
            return FileBackend(file_path=str(carpeta)).send_messages(messages)
        for m in messages:
            originales = ", ".join(m.to + m.cc + m.bcc)
            m.subject = f"[DÉMO → {originales}] {m.subject}"
            m.to, m.cc, m.bcc = [d], [], []
            m.reply_to = []
        real = get_connection(getattr(settings, "DEMO_EMAIL_REAL_BACKEND", "django.core.mail.backends.smtp.EmailBackend"))
        return real.send_messages(messages)
