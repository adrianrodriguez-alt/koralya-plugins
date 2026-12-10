"""Graba los puntos del vídeo a partir de un guion JSON (sin escribir Python).

python grabar.py <carpeta del vídeo> [--solo m606,m650]

Lee <carpeta>/grabacion.json:
{"puntos": [
  {"id": "m606", "movil": false, "pasos": [
     {"ir": "/projets/", "espera": 1.5}, {"marca": "s1"},
     {"clic": "a:has-text('Maison à marquer')", "despues": 1.8}, {"marca": "s2"},
     {"escribir": ["#id_titre", "Projet démo"]}, {"pasar": "nav >> text=Commercial"},
     {"arrastrar": [".kcard >> nth=0", ".kcol:nth-child(2) .kcards"]}, {"scroll": 400},
     {"tecla": "Escape"}, {"esperar": ".resultat"}, {"pausa": 2.5}]}
]}
Marcas s1, s2…: inicio de cada paso de la ficha (subtítulos de los puntos sin voz). Pon una por paso.
Para lógica que no cabe aquí, escribe rec/<id>.py con rec_lib.Rec (ver references/grabacion.md).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rec_lib import Rec  # noqa: E402


def grabar(trabajo, p):
    r = Rec(p["id"], trabajo=trabajo, mobile=p.get("movil", False))
    pg = r.pg
    for s in p["pasos"]:
        if "ir" in s:
            r.goto(s["ir"], s.get("espera", 1.2))
        elif "marca" in s:
            r.mark(s["marca"])
        elif "clic" in s:
            r.click(s["clic"], after=s.get("despues", 1.2))
        elif "escribir" in s:
            r.type(s["escribir"][0], s["escribir"][1], after=s.get("despues", 0.8))
        elif "elegir" in s:
            r.click(s["elegir"][0], after=0.3)
            pg.locator(s["elegir"][0]).first.select_option(s["elegir"][1])
            r.pause(s.get("despues", 1.0))
        elif "pasar" in s:
            r.hover(s["pasar"], after=s.get("despues", 0.8))
        elif "arrastrar" in s:
            r.drag(s["arrastrar"][0], s["arrastrar"][1], after=s.get("despues", 1.2))
        elif "foco" in s:
            r.foco(s["foco"])
            r.pause(s.get("despues", 0.3))
        elif "scroll" in s:
            r.scroll(s["scroll"])
        elif "tecla" in s:
            pg.keyboard.press(s["tecla"])
            r.pause(s.get("despues", 0.8))
        elif "esperar" in s:
            pg.wait_for_selector(s["esperar"], timeout=s.get("timeout", 90000))
        elif "pausa" in s:
            r.pause(s["pausa"])
        else:
            raise SystemExit(f"{p['id']}: paso desconocido {s}")
    dst, errs = r.close()
    meta = json.loads((Path(trabajo) / "rec" / f"{p['id']}.json").read_text(encoding="utf-8"))
    print(f"{p['id']}: {meta['duree']} s · {len(meta['clicks'])} clics · {len(meta['marks'])} marcas" + (f" · {len(errs)} ERRORES" if errs else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trabajo")
    ap.add_argument("--solo")
    a = ap.parse_args()
    T = Path(a.trabajo).resolve()
    g = json.loads((T / "grabacion.json").read_text(encoding="utf-8"))
    solo = set(a.solo.split(",")) if a.solo else None
    for p in g["puntos"]:
        if solo and p["id"] not in solo:
            continue
        grabar(T, p)


if __name__ == "__main__":
    main()
