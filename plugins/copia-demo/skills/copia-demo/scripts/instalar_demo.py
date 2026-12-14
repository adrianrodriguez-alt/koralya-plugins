"""Instala la copia de demostración en un proyecto Django (solo ficheros del repositorio; no despliega nada).

python instalar_demo.py <raíz del proyecto> --host demo-cliente.koralya.com --testers a@koralya.es,b@koralya.es
                        [--settings paquete.settings] [--puerto 8090] [--forzar]

Hace:
  - copia la app koralya_demo/ a la raíz del proyecto;
  - crea <paquete>/settings_demo.py que hereda de los settings de producción (base, media, cookies, correos, logs propios);
  - añade a urls.py las rutas /__demo__/ (solo existen con DEMO = True);
  - crea demo/ y añade a .gitignore la base, media, instantáneo, logs y correos de la demo;
  - escribe deploy/demo/<slug>-demo.service y nginx.conf listos para revisar (NO los instala).
No toca la base de producción ni ningún servicio.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

A = Path(__file__).resolve().parent.parent / "assets"
GITIGNORE = ["demo/db_demo.sqlite3*", "demo/media/", "demo/instantane/", "demo/logs/", "demo/correos/", "demo/mail_choix.json",
             "demo/ultimo_reinicio.json"]
URLS_SNIPPET = '''

# Copia de demostración (solo con settings_demo: DEMO = True). Skill copia-demo de Koralya.
from django.conf import settings as _settings_demo
if getattr(_settings_demo, "DEMO", False):
    from django.urls import include as _include_demo, path as _path_demo
    urlpatterns += [_path_demo("__demo__/", _include_demo("koralya_demo.urls"))]
'''


def settings_de(raiz):
    m = (raiz / "manage.py").read_text(encoding="utf-8")
    r = re.search(r"DJANGO_SETTINGS_MODULE['\"]\s*,\s*['\"]([\w.]+)['\"]", m)
    if not r:
        sys.exit("No encuentro DJANGO_SETTINGS_MODULE en manage.py: pásalo con --settings")
    return r.group(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raiz")
    ap.add_argument("--host", required=True, help="dominio de la demo, p. ej. cliente-demo.koralya.com")
    ap.add_argument("--testers", default="", help="correos que pueden recibir los e-mails de la demo")
    ap.add_argument("--settings")
    ap.add_argument("--puerto", type=int, default=8090)
    ap.add_argument("--forzar", action="store_true", help="sobrescribe koralya_demo/ y settings_demo.py si existen")
    a = ap.parse_args()
    raiz = Path(a.raiz).resolve()
    base = a.settings or settings_de(raiz)
    paquete = base.rsplit(".", 1)[0] if "." in base else ""
    carpeta = raiz.joinpath(*paquete.split(".")) if paquete else raiz
    settings_demo_mod = (paquete + "." if paquete else "") + "settings_demo"
    slug = re.sub(r"[^a-z0-9]+", "", (paquete.split(".")[0] if paquete else raiz.name).lower()) or "proyecto"

    # 1. app
    dst = raiz / "koralya_demo"
    if dst.exists() and not a.forzar:
        print(f"koralya_demo/ ya existe (usa --forzar para actualizarla)")
    else:
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(A / "koralya_demo", dst, ignore=shutil.ignore_patterns("__pycache__"))
        print(f"app: {dst}")

    # 2. settings_demo
    sd = carpeta / "settings_demo.py"
    if sd.exists() and not a.forzar:
        print(f"{sd} ya existe: no lo piso")
    else:
        testers = [t.strip() for t in a.testers.split(",") if t.strip()]
        txt = (A / "settings_demo.py.tpl").read_text(encoding="utf-8")
        for k, v in {"__PROYECTO__": raiz.name, "__SETTINGS_DEMO__": settings_demo_mod, "__SETTINGS_BASE__": base,
                     "__SLUG__": slug, "__HOST__": a.host, "__TESTERS__": repr(testers)}.items():
            txt = txt.replace(k, v)
        sd.write_text(txt, encoding="utf-8")
        print(f"settings: {sd}")

    # 3. urls
    urls_mod = None
    try:
        sys.path.insert(0, str(raiz))
        import importlib
        import os
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", base)
        txt_base = (carpeta / (base.rsplit(".", 1)[-1] + ".py")).read_text(encoding="utf-8")
        r = re.search(r"ROOT_URLCONF\s*=\s*['\"]([\w.]+)['\"]", txt_base)
        urls_mod = r.group(1) if r else None
    except Exception:
        pass
    if urls_mod:
        up = raiz.joinpath(*urls_mod.split(".")).with_suffix(".py")
        u = up.read_text(encoding="utf-8")
        if "koralya_demo.urls" in u:
            print(f"urls: ya incluye /__demo__/")
        else:
            up.write_text(u.rstrip() + URLS_SNIPPET, encoding="utf-8")
            print(f"urls: /__demo__/ añadido a {up}")
    else:
        print("AVISO: no encuentro ROOT_URLCONF; añade a mano en urls.py:" + URLS_SNIPPET)

    # 4. demo/ y .gitignore
    for d in ("demo", "demo/media", "demo/logs"):
        (raiz / d).mkdir(parents=True, exist_ok=True)
    gi = raiz / ".gitignore"
    actual = gi.read_text(encoding="utf-8") if gi.exists() else ""
    faltan = [l for l in GITIGNORE if l not in actual]
    if faltan:
        gi.write_text(actual.rstrip() + "\n\n# Copia de demostración (datos ficticios, no van al repositorio)\n" + "\n".join(faltan) + "\n", encoding="utf-8")
        print(f".gitignore: {len(faltan)} líneas de la demo añadidas")

    # 5. despliegue (para revisar, no se instala)
    dep = raiz / "deploy" / "demo"
    dep.mkdir(parents=True, exist_ok=True)
    wsgi = (paquete + ".wsgi:application") if paquete else "wsgi:application"
    repl = {"__SLUG__": slug, "__PROYECTO__": raiz.name, "__RUTA__": "/var/www/" + raiz.name, "__SETTINGS_DEMO__": settings_demo_mod,
            "__PYTHON__": f"/var/www/{raiz.name}/venv/bin/python", "__WSGI__": wsgi, "__PUERTO__": str(a.puerto), "__HOST__": a.host,
            "__STATIC_ROOT__": f"/var/www/{raiz.name}/staticfiles"}
    for tpl, nombre in (("demo.service.tpl", f"{slug}-demo.service"), ("nginx.conf.tpl", f"{slug}-demo.nginx.conf")):
        t = (A / "despliegue" / tpl).read_text(encoding="utf-8")
        for k, v in repl.items():
            t = t.replace(k, v)
        (dep / nombre).write_text(t, encoding="utf-8")
    print(f"despliegue (revisar rutas antes de instalar): {dep}")
    print(f"\nSiguiente: migrar la base de la demo y cargar datos ficticios:\n"
          f"  DJANGO_SETTINGS_MODULE={settings_demo_mod} python manage.py migrate\n"
          f"  (datos ficticios: references/datos.md)  →  python manage.py demo_instantane --settings={settings_demo_mod}\n"
          f"  python manage.py demo_estado --settings={settings_demo_mod}")


if __name__ == "__main__":
    main()
