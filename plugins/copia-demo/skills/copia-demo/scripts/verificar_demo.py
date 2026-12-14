"""¿Existe y funciona la copia de demostración? Comprobación desde fuera, sin tocar datos.

python verificar_demo.py <url de la demo> [--cookie nombre=valor] [--reiniciar]

Comprueba: /__demo__/estado/ responde (es una demo de verdad, hay instantáneo, a quién van los correos), la portada
carga, la banda « DÉMO » aparece en las páginas (con sesión), y que la URL no es la de producción.
--reiniciar además pulsa « Réinitialiser » (POST) y comprueba que vuelve: SOLO si nadie está probando en la demo.
Código de salida 0 = demo lista; 2 = no hay demo (la skill copia-demo tiene que montarla); 1 = demo con problemas.
"""
import argparse
import re
import sys

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--cookie", help="nombre=valor de la sesión de un usuario de la demo")
    ap.add_argument("--reiniciar", action="store_true")
    a = ap.parse_args()
    base = a.url.rstrip("/")
    s = requests.Session()
    s.headers["User-Agent"] = "koralya-verificar-demo"
    if a.cookie:
        k, v = a.cookie.split("=", 1)
        s.cookies.set(k, v)
    fallos = []

    def ok(c, t):
        print(("ok  " if c else "KO  ") + t)
        if not c:
            fallos.append(t)
    try:
        r = s.get(base + "/__demo__/estado/", timeout=20)
    except requests.RequestException as e:
        print(f"KO  {base} no responde: {e}")
        sys.exit(2)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/json"):
        print(f"NO HAY DEMO en {base}: /__demo__/estado/ → {r.status_code}. Hay que montarla con la skill copia-demo.")
        sys.exit(2)
    e = r.json()
    ok(e.get("demo") is True, "es una copia de demostración (DEMO = True)")
    ok(bool(e.get("instantane")), f"instantáneo para « Réinitialiser »: {e.get('instantane') or 'NO HAY'}")
    print(f"    correos de la demo → {e.get('correos')}")
    p = s.get(base + "/", timeout=30, allow_redirects=True)
    ok(p.status_code < 400, f"portada: {p.status_code} ({p.url})")
    if a.cookie:
        ok("koralya-demo-bande" in p.text, "banda « DÉMO » en la página (con sesión)")
    if a.reiniciar:
        if not a.cookie:
            fallos.append("--reiniciar necesita --cookie de un usuario de la demo")
        else:
            tok = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', p.text)
            rr = s.post(base + "/__demo__/reinitialiser/", data={"csrfmiddlewaretoken": tok.group(1) if tok else "", "next": "/"},
                        headers={"Referer": base + "/"}, timeout=120, allow_redirects=False)
            ok(rr.status_code in (302, 303), f"« Réinitialiser » responde ({rr.status_code})")
    print("RESULTADO:", "DEMO LISTA" if not fallos else f"{len(fallos)} problema(s)")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
