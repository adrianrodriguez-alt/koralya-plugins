"""Auditoría para la demo: llamadas a servicios externos y datos personales escritos en el código.

python auditar_externos.py <raíz del proyecto> [--salida auditoria_demo.md]

Lista, con fichero:línea, cada sitio donde el código:
  - llama a un servicio externo (HTTP, correo SMTP directo, Microsoft Graph, LinkedIn/Instagram/Facebook, IA de pago,
    pagos, SMS, almacenamiento en la nube, webs oficiales…): en demo tiene que llevar una guarda `en_demo()` que
    devuelva un resultado simulado, o el host tiene que estar en DEMO_HOSTS_PERMITIDOS con motivo;
  - tiene tareas programadas (cron, celery beat) que en la demo no deben correr;
  - lleva correos o teléfonos escritos a mano (constantes, tooltips): posibles datos personales reales que la demo enseñaría.
La capa de red de koralya_demo ya bloquea lo que se escape, pero una guarda explícita evita errores en pantalla.
"""
import argparse
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

PATRONES = [
    ("HTTP saliente", r"\brequests\.(get|post|put|patch|delete|request|Session)\b|\bhttpx\.|\burllib\.request\.urlopen|\baiohttp\.ClientSession"),
    ("Correo directo (sin EMAIL_BACKEND)", r"\bsmtplib\.SMTP|\bimaplib\.IMAP4|\bpoplib\."),
    ("Microsoft 365 / Graph", r"graph\.microsoft\.com|\bmsal\b|\bO365\b|sharepoint|outlook\.office"),
    ("Redes sociales", r"linkedin\.com|api\.linkedin|graph\.facebook\.com|instagram|graph\.instagram|twitter\.com|api\.x\.com"),
    ("IA de pago", r"\bopenai\b|\banthropic\b|api\.mistral|generativelanguage\.googleapis|elevenlabs"),
    ("Pagos / bancos", r"\bstripe\b|paypal|gocardless|\bqonto\b|bridgeapi|plaid"),
    ("SMS / mensajería", r"\btwilio\b|vonage|whatsapp|sendinblue|brevo|mailjet|sendgrid|mailchimp"),
    ("Nube / ficheros", r"\bboto3\b|storage\.googleapis|dropbox|\bgoogleapiclient\b|drive\.google"),
    ("Webs oficiales / fiscales", r"\.gouv\.fr|\.gob\.es|\.public\.lu|\binsee\b|sirene|\bvies\b|europa\.eu"),
    ("ERP / CRM externos", r"sellsy|pennylane|wavesoft|odoo|hubspot|salesforce|pipedrive|zoho"),
    ("Tareas programadas", r"CRONJOBS|crontab|celery\.schedules|beat_schedule|@periodic_task|APScheduler|BackgroundScheduler"),
]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
TEL = re.compile(r"(?<!\d)(?:\+?\d{2,3}[\s.]?)?(?:\d[\s.]?){9,10}(?!\d)")
IGNORAR_DIRS = {"venv", ".venv", "env", "node_modules", ".git", "migrations", "static", "staticfiles", "media", "demo", "koralya_demo", "__pycache__", "tests"}
IGNORAR_EMAIL = re.compile(r"example\.(com|org)|\.(invalid|test|local|example)$|@localhost|noreply|no-reply|@koralya\.|@herahub\.|\{|%")


def ficheros(raiz):
    for p in raiz.rglob("*"):
        if p.is_file() and p.suffix in (".py", ".html", ".js") and not (set(p.relative_to(raiz).parts) & IGNORAR_DIRS):
            yield p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raiz")
    ap.add_argument("--salida")
    a = ap.parse_args()
    raiz = Path(a.raiz).resolve()
    hallazgos, personales = {}, []
    for f in ficheros(raiz):
        try:
            lineas = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        rel = f.relative_to(raiz)
        guardado = any("en_demo(" in l or "settings.DEMO" in l for l in lineas)
        for n, l in enumerate(lineas, 1):
            s = l.strip()
            if s.startswith("#") or s.startswith("//"):
                continue
            if f.suffix == ".py":
                for cat, pat in PATRONES:
                    if re.search(pat, l, re.I):
                        hallazgos.setdefault(cat, []).append((f"{rel}:{n}", s[:110], guardado))
            for m in EMAIL.findall(l):
                if not IGNORAR_EMAIL.search(m) and not m.endswith((".png", ".jpg", ".svg", ".css", ".js")):
                    personales.append((f"{rel}:{n}", f"correo « {m} »"))
            if f.suffix == ".py" and TEL.search(l) and re.search(r"t[ée]l|phone|mobile|portable|gsm", l, re.I):
                personales.append((f"{rel}:{n}", f"teléfono en « {s[:70]} »"))
    out = ["# Auditoría para la copia de demostración", ""]
    total = 0
    for cat, _ in PATRONES:
        if cat not in hallazgos:
            continue
        out.append(f"## {cat}")
        for donde, linea, guardado in hallazgos[cat]:
            total += 1
            out.append(f"- [{'guarda en el fichero' if guardado else 'SIN GUARDA'}] `{donde}` — `{linea}`")
        out.append("")
    if personales:
        out.append("## Posibles datos personales escritos en el código")
        out += [f"- `{d}` — {t}" for d, t in personales[:200]]
        out.append("")
    out.append(f"**{total} llamadas externas o tareas** · **{len(personales)} posibles datos personales**. "
               "Para cada llamada: guarda `en_demo()` con resultado simulado (references/externos.md). "
               "Para cada dato personal: que en la demo salga uno ficticio.")
    txt = "\n".join(out)
    if a.salida:
        Path(a.salida).write_text(txt, encoding="utf-8")
        print(f"{a.salida}: {total} llamadas externas/tareas · {len(personales)} posibles datos personales")
    else:
        print(txt)


if __name__ == "__main__":
    main()
