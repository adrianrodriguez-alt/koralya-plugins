"""Lista de mejoras del vídeo (mejoras.json), venga de donde venga, y estimación de la duración.

python mejoras.py desde-changelog <changelog.json> -o mejoras.json   # respuesta de get_changelog (Koralya) guardada
python mejoras.py desde-guia      <guia.json>      -o mejoras.json   # guía de la skill preparar-reunion
python mejoras.py validar  mejoras.json
python mejoras.py estimar  mejoras.json [--duracion 300] [--idioma fr] [--con-voz]

Desde un .md (REGISTRO_MEJORAS.md, notas…), Claude escribe mejoras.json a mano con este mismo formato y lo valida.

Formato (el de la guía de novedades):
{"zonas": [{"id": "projets", "es": ["Proyectos", "subtítulo"], "fr": ["Projets", "…"]}],
 "origenes": [{"id": "tickets", "color": "#b45309", "es": "Tickets", "fr": "Tickets"}],
 "items": [{"id": "m606", "z": "projets", "o": "tickets", "code": "HH-3088", "d": "02/11",
            "url": "https://<demo>/projets/", "t": "g|p",
            "es": {"n": "Título corto", "h": "Una frase", "q": "Antes: …\\nAhora: …", "s": ["paso 1", "paso 2"]},
            "fr": {…mismo número de pasos…}}]}
El orden de items es el del vídeo (por zonas, en el orden en que se navega la aplicación).
"""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

CPS = 15            # caracteres por segundo que lee un narrador
INTRO_S, OUTRO_S, ZONA_S, TITULO_S = 9.0, 7.0, 2.2, 2.6
MIN_PUNTO_S = 9.0   # por debajo, un punto no se entiende: mejor quitar o agrupar puntos


def _slug(x):
    return x.get("slug") or x.get("id") if isinstance(x, dict) else x


def desde_changelog(d):
    d = d.get("result", d)
    zonas = sorted(d.get("zonas", []), key=lambda z: z.get("orden", 0))
    zonas = [{"id": z["slug"], "es": z["es"], "fr": z["fr"]} for z in zonas]
    origenes = [{"id": o["slug"], "color": o.get("color", "#64748b"), "es": o["es"], "fr": o["fr"],
                 "reunion": o.get("reunion", False), "ticket": o.get("ticket", False)} for o in d.get("origenes", [])]
    cambios = []

    def buscar(x):
        if isinstance(x, dict):
            if isinstance(x.get("textos"), dict) and ("es" in x["textos"] or "fr" in x["textos"]):
                cambios.append(x)
                return
            for v in x.values():
                buscar(v)
        elif isinstance(x, list):
            for v in x:
                buscar(v)
    buscar(d.get("cambios", d))
    orden_z = {z["id"]: i for i, z in enumerate(zonas)}
    items = []
    for c in cambios:
        tx = c["textos"]
        it = {"id": f"c{c.get('id', len(items) + 1)}", "z": _slug(c.get("zona")) or "", "o": _slug(c.get("origen")) or "",
              "code": c.get("codigo") or "", "d": c.get("fecha") or "", "url": c.get("url") or "", "t": c.get("burbuja") or "",
              "es": {k: tx.get("es", {}).get(k) for k in ("n", "h", "q", "s") if tx.get("es", {}).get(k) is not None},
              "fr": {k: tx.get("fr", {}).get(k) for k in ("n", "h", "q", "s") if tx.get("fr", {}).get(k) is not None}}
        if c.get("reunion"):
            it["reunion"] = True
        if c.get("textos") is False or not (it["es"] or it["fr"]):
            print(f"AVISO: el cambio {c.get('id')} viene sin textos (lista larga): léelo con get_changelog(cliente, cambio={c.get('id')})")
        items.append(it)
    items.sort(key=lambda i: orden_z.get(i["z"], 999))   # sort estable: respeta el orden dentro de cada zona
    if not items:
        print("AVISO: el periodo no tiene cambios en formato novedades. ¿Periodo anterior? get_periodo / get_changelog(cliente, periodo=…)")
    return {"zonas": zonas, "origenes": origenes, "items": items, "portada": d.get("portada", {})}


def desde_guia(g):
    return {k: g[k] for k in ("zonas", "origenes", "items") if k in g}


def validar(m, idioma=None):
    err, avi = [], []
    zonas = {z["id"] for z in m.get("zonas", [])}
    ids = set()
    for i in m.get("items", []):
        if i["id"] in ids:
            err.append(f"id repetido: {i['id']}")
        ids.add(i["id"])
        if i.get("z") not in zonas:
            err.append(f"{i['id']}: zona « {i.get('z')} » no está en zonas")
        for l in ("es", "fr"):
            if l in i and not i[l].get("n"):
                err.append(f"{i['id']}: falta {l}.n (título)")
        langs = [l for l in ("es", "fr") if l in i]
        if idioma and idioma not in langs:
            err.append(f"{i['id']}: no tiene textos en {idioma}, el idioma del vídeo")
        if len(langs) == 2 and len(i["es"].get("s", [])) != len(i["fr"].get("s", [])):
            avi.append(f"{i['id']}: distinto número de pasos ES/FR")
        if not i.get("url"):
            avi.append(f"{i['id']}: sin url de partida (la grabación tendrá que saber dónde empezar)")
        if not (i.get(idioma or "fr") or i.get("es") or {}).get("s"):
            avi.append(f"{i['id']}: sin pasos: el punto se grabará pero sin subtítulos de pasos si no hay voz")
    return err, avi


def complejidad(i, lang):
    t = i.get(lang) or i.get("es") or {}
    pasos = len(t.get("s", [])) or 1
    largo = len(t.get("q", "")) + sum(len(s) for s in t.get("s", []))
    return pasos, largo


def estimar(m, idioma="fr", duracion=None, con_voz=False):
    filas = []
    zonas_usadas = []
    for i in m["items"]:
        if i["z"] not in zonas_usadas:
            zonas_usadas.append(i["z"])
        pasos, largo = complejidad(i, idioma)
        # voz: 170 caracteres de base + 70 por paso, entre 200 y 450 (≈ 13-30 s); grabación: ~4 s por paso + 3 s
        chars = max(200, min(450, 170 + 70 * pasos + (40 if largo > 400 else 0)))
        rec_s = 3 + 4.2 * pasos
        voz_s = chars / CPS
        seg = TITULO_S + max(rec_s, voz_s + 2.4 if con_voz else rec_s + 0.8 * pasos)
        filas.append({"id": i["id"], "titulo": (i.get(idioma) or i.get("es") or {}).get("n", ""), "pasos": pasos,
                      "caracteres_voz": chars, "segundos": round(seg, 1), "prioridad": 0 if i.get("t") == "p" else (2 if i.get("reunion") or i.get("t") == "g" else 1)})
    fijo = INTRO_S + OUTRO_S + ZONA_S * len(zonas_usadas)
    total = fijo + sum(f["segundos"] for f in filas)
    res = {"puntos": len(filas), "zonas": len(zonas_usadas), "total_s": round(total), "fijo_s": round(fijo), "filas": filas}
    if duracion:
        k = (duracion - fijo) / max(1, total - fijo)
        res["factor"] = round(k, 2)
        if k < 0.65 or min(f["segundos"] for f in filas) * k < MIN_PUNTO_S:
            sobran = sorted(filas, key=lambda f: (f["prioridad"], -f["segundos"]))
            quitar, ahorro, falta = [], 0, total - duracion
            for f in sobran:
                if ahorro >= falta:
                    break
                quitar.append(f["id"])
                ahorro += f["segundos"] + 0.3
            res["propuesta"] = (f"{duracion} s no da para {len(filas)} puntos bien explicados (harían falta ~{round(total)} s). "
                                f"Propón quitar o agrupar: {', '.join(quitar)} (los de menor prioridad), o subir la duración.")
        else:
            for f in filas:
                f["caracteres_voz"] = int(max(160, min(480, f["caracteres_voz"] * min(k, 1.3))))
                f["segundos"] = round(max(MIN_PUNTO_S, f["segundos"] * min(max(k, 0.65), 1.3)), 1)
            res["total_s"] = round(fijo + sum(f["segundos"] for f in filas))
    return res


def esqueleto(m, est, idioma, desde=""):
    """guiones.json de partida: un texto por punto con su presupuesto. Claude lo reescribe en lenguaje natural."""
    intro = {"fr": f"Voici les améliorations apportées à la plateforme depuis {desde or 'la dernière réunion'}. Chaque point est montré dans la démonstration, avec des données fictives.",
             "es": f"Estas son las mejoras de la plataforma desde {desde or 'la última reunión'}. Cada punto se enseña en la demostración, con datos ficticios.",
             "en": f"Here are the improvements to the platform since {desde or 'our last meeting'}. Each one is shown in the demo, with sample data."}
    outro = {"fr": "Pour aller plus loin, le guide détaillé reprend chaque point, étape par étape.",
             "es": "Para saber más, la guía detallada repasa cada punto paso a paso.",
             "en": "For more detail, the step-by-step guide covers every point."}
    fil = {f["id"]: f for f in est["filas"]}
    puntos = []
    for i in m["items"]:
        t = i.get(idioma) or i.get("es") or {}
        puntos.append({"id": i["id"], "titulo": t.get("n", ""), "max_caracteres": fil[i["id"]]["caracteres_voz"],
                       "base": t.get("q", ""), "pasos": t.get("s", []), "texto": ""})
    return {"idioma": idioma, "intro": intro.get(idioma, intro["fr"]), "outro": outro.get(idioma, outro["fr"]), "puntos": puntos}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=("desde-changelog", "desde-guia", "validar", "estimar", "esqueleto-guion"))
    ap.add_argument("entrada")
    ap.add_argument("-o", "--salida")
    ap.add_argument("--duracion", type=float)
    ap.add_argument("--idioma", default="fr")
    ap.add_argument("--con-voz", action="store_true")
    ap.add_argument("--desde", default="")
    a = ap.parse_args()
    d = json.loads(Path(a.entrada).read_text(encoding="utf-8"))
    if a.accion in ("desde-changelog", "desde-guia"):
        m = desde_changelog(d) if a.accion == "desde-changelog" else desde_guia(d)
        out = Path(a.salida or "mejoras.json")
        out.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        err, avi = validar(m, a.idioma)
        print(f"{out}: {len(m['items'])} mejoras en {len({i['z'] for i in m['items']})} zonas")
        for x in avi:
            print("AVISO:", x)
        for x in err:
            print("ERROR:", x)
        sys.exit(1 if err else 0)
    if a.accion == "validar":
        err, avi = validar(d, a.idioma)
        for x in avi:
            print("AVISO:", x)
        for x in err:
            print("ERROR:", x)
        print("OK" if not err else f"{len(err)} error(es)")
        sys.exit(1 if err else 0)
    r = estimar(d, a.idioma, a.duracion, a.con_voz)
    if a.accion == "esqueleto-guion":
        out = Path(a.salida or "guiones.json")
        if out.exists():
            sys.exit(f"{out} ya existe: no lo piso")
        out.write_text(json.dumps(esqueleto(d, r, a.idioma, a.desde), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{out}: {len(r['filas'])} puntos para escribir (campo « texto », máx. « max_caracteres »)")
        return
    for f in r["filas"]:
        print(f"{f['id']:>10} · {f['pasos']} pasos · ~{f['segundos']:>5} s · voz {f['caracteres_voz']} car. · {f['titulo'][:50]}")
    m_, s_ = divmod(r["total_s"], 60)
    print(f"TOTAL ≈ {m_} min {s_:02d} s · {r['puntos']} puntos en {r['zonas']} zonas · voz ≈ {sum(f['caracteres_voz'] for f in r['filas']) + 330} caracteres")
    if r.get("propuesta"):
        print("PROPUESTA:", r["propuesta"])
    if a.salida:
        Path(a.salida).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
