"""Línea de tiempo del vídeo (remotion/src/manifest.json) + subtítulos .srt, a partir de lo que haya en la carpeta.

python manifest.py <carpeta del vídeo> [--hasta N] [--sin-zoom] [--sin-sfx]

Lee: video.json, mejoras.json (orden), guiones.json (voz, si hay), rec/<id>.mp4|json, audio/<id>.mp3|json, sonidos/.
Cada punto va CON voz si existe audio/<id>.mp3 (subtítulos de la voz) y SIN voz si no (subtítulos = pasos de la guía,
sincronizados con las marcas s1, s2… de la grabación). Así se puede montar ya y añadir la voz después sin regrabar.
"""
import argparse
import colorsys
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rec_lib import ffmpeg  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

FPS = 30
TEXTOS = {
    "fr": {"intro_titulo": "Améliorations et corrections\nde la plateforme", "intro_desde": "depuis le {desde}", "realizado": "Réalisé par",
           "kicker": "Partie", "lateral": "Démonstration · données fictives", "movil": "Sur téléphone",
           "outro_kicker": "Pour aller plus loin", "outro_titulo": "Guide détaillé, point par point", "outro_sin_guia": "Merci de votre attention"},
    "es": {"intro_titulo": "Mejoras y correcciones\nde la plataforma", "intro_desde": "desde el {desde}", "realizado": "Realizado por",
           "kicker": "Parte", "lateral": "Demostración · datos ficticios", "movil": "En el móvil",
           "outro_kicker": "Para saber más", "outro_titulo": "Guía detallada, punto por punto", "outro_sin_guia": "Gracias por vuestra atención"},
    "en": {"intro_titulo": "Platform improvements\nand fixes", "intro_desde": "since {desde}", "realizado": "Made by",
           "kicker": "Part", "lateral": "Demo · sample data", "movil": "On mobile",
           "outro_kicker": "Want more detail?", "outro_titulo": "Step-by-step guide", "outro_sin_guia": "Thank you"},
}
PETITS = {"le", "la", "les", "de", "du", "des", "à", "au", "aux", "et", "un", "une", "en", "sur", "dans", "par", "pour", "que", "qui",
          "l'", "d'", "el", "los", "las", "del", "y", "con", "por", "para", "a", "the", "of", "to", "and", "in", "on"}


# ---------- utilidades ----------
def dur(f):
    o = subprocess.run([ffmpeg(), "-i", str(f)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", o).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgbhex(c):
    return "#" + "".join(f"{round(max(0, min(1, x)) * 255):02x}" for x in c)


def tema(color, fuente):
    r, g, b = hexrgb(color)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    fondo = rgbhex(colorsys.hls_to_rgb(h, 0.14, min(s, 0.35)))     # oscuro teñido del color del cliente
    fondo2 = rgbhex(colorsys.hls_to_rgb(h, 0.08, min(s, 0.30)))
    claro = rgbhex(colorsys.hls_to_rgb(h, 0.80, min(s, 0.55)))
    css = f"https://fonts.googleapis.com/css2?family={fuente.replace(' ', '+')}:wght@400;500;600;700&display=swap"
    return {"fondo": fondo, "fondo2": fondo2, "acento": color, "claro": claro, "texto": "#2c323a",
            "font": fuente, "fontCss": css}


def split2(txt, maxl=50):
    if len(txt) <= maxl:
        return txt
    best, bi = 10 ** 9, None
    for k, c in enumerate(txt):
        if c == " ":
            l1, l2 = txt[:k], txt[k + 1:]
            sc = abs(len(l1) - len(l2)) - (6 if l1.endswith(",") else 0) + (1000 if len(l1) > maxl or len(l2) > maxl else 0)
            if sc < best:
                best, bi = sc, k
    return txt[:bi] + "\n" + txt[bi + 1:] if bi else txt


def cues_voz(al, offset_s, maxl=50):
    """Subtítulos de la voz: palabras con tiempo (ElevenLabs) → bloques de 2 líneas, cortados en fin de frase."""
    NB = " "
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    toks, cur, a0, b0 = [], "", None, None
    for c, a, b in zip(ch, st, en):
        if c.isspace():
            if cur:
                toks.append([cur, a0, b0])
                cur = ""
            continue
        if not cur:
            a0 = a
        cur += c
        b0 = b
    if cur:
        toks.append([cur, a0, b0])
    m = []
    for t in toks:
        if m and (t[0] in ("»", ":", ";", "?", "!", "%") or t[0].startswith("»")):
            m[-1][0] += NB + t[0]
            m[-1][2] = t[2]
            continue
        if m and (m[-1][0].endswith("«") or re.fullmatch(r"[\d/,.]+", m[-1][0])):
            m[-1][0] += NB + t[0]
            m[-1][2] = t[2]
            continue
        m.append(t)
    blocs, buf = [], []

    def close():
        if buf:
            blocs.append({"text": split2(" ".join(w[0] for w in buf), maxl), "start": buf[0][1], "end": buf[-1][2]})
        buf.clear()
    for w in m:
        if buf and len(" ".join(x[0] for x in buf + [w])) > 2 * maxl - 4:
            cut = max((i for i, x in enumerate(buf) if x[0].endswith(",")), default=None)
            if cut is not None and cut >= 2:
                rest = buf[cut + 1:]
                del buf[cut + 1:]
                close()
                buf.extend(rest)
            else:
                rest = []
                while len(buf) > 2 and buf[-1][0].lower() in PETITS:
                    rest.insert(0, buf.pop())
                close()
                buf.extend(rest)
        buf.append(w)
        if re.search(r"[.!?…]$", w[0]) and len(" ".join(x[0] for x in buf)) > 18:
            close()
    close()
    for k, x in enumerate(blocs):
        nxt = blocs[k + 1]["start"] if k + 1 < len(blocs) else x["end"] + 1.5
        x["end"] = min(max(x["end"] + 0.25, x["start"] + 1.1), nxt - 0.04)
        x["start"] += offset_s
        x["end"] += offset_s
    return blocs


def trozos(txt, maxc=92):
    """Un paso de la guía en bloques legibles (≤ 2 líneas), cortando en la puntuación si se puede."""
    NB = " "
    txt = re.sub(r"\s+([:;?!»%])", NB + r"\1", txt.strip())
    txt = re.sub(r"«\s+", "«" + NB, txt)
    out, cur = [], ""
    for w in txt.split(" "):
        if cur and len(cur) + 1 + len(w) > maxc:
            k = max(cur.rfind(", "), cur.rfind(" ; "), cur.rfind(" : "), cur.rfind(" › "))
            if k > maxc * 0.45:
                out.append(cur[:k + 1].strip())
                cur = cur[k + 1:].strip()
            else:
                out.append(cur)
                cur = ""
        cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    for i in range(len(out) - 1):
        ws = out[i].split(" ")
        while len(ws) > 3 and ws[-1].lower() in PETITS:
            out[i + 1] = ws.pop() + " " + out[i + 1]
        out[i] = " ".join(ws)
    return out


def cues_pasos(pasos, debuts, fin):
    res = []
    for i, e in enumerate(pasos):
        a = debuts[i]
        b = debuts[i + 1] if i + 1 < len(pasos) else fin
        ms = trozos(e)
        tot = sum(len(x) for x in ms) or 1
        t0 = a
        for x in ms:
            d = (b - a) * len(x) / tot
            res.append({"text": split2(x), "start": t0, "end": t0 + d - 0.06})
            t0 += d
    return res


def imagenes_bornes(T, R, nom, trim_s):
    (R / "public" / "img" / "rec").mkdir(parents=True, exist_ok=True)
    a, b = R / "public" / "img" / "rec" / f"{nom}_debut.jpg", R / "public" / "img" / "rec" / f"{nom}_fin.jpg"
    src = T / "rec" / f"{nom}.mp4"
    subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-ss", f"{trim_s:.3f}", "-i", str(src), "-frames:v", "1", "-q:v", "2", str(a)], check=True)
    subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-sseof", "-0.4", "-i", str(src), "-frames:v", "1", "-q:v", "2", "-update", "1", str(b)], check=True)
    return f"img/rec/{nom}_debut.jpg", f"img/rec/{nom}_fin.jpg"


def zoom_kf(clicks, hold_s, trim, rate, vid_s, desde_s=3.3, escala=1.45):
    """Fotogramas clave de zoom hacia cada clic: se acerca 0,6 s antes, sigue los clics seguidos (< 2,8 s)
    y se aleja 1,4 s después del último. Nada durante la tarjeta del título (desde_s)."""
    pts = []
    for c in clicks:
        ts = hold_s + (c["t"] - trim) / rate
        if desde_s <= ts <= hold_s + vid_s - 0.5:
            pts.append((ts, c))
    if not pts:
        return []
    grupos, g = [], [pts[0]]
    for p in pts[1:]:
        if p[0] - g[-1][0] < 2.8:
            g.append(p)
        else:
            grupos.append(g)
            g = [p]
    grupos.append(g)
    kf = [[0, 1, 50, 50]]
    for g in grupos:
        a = g[0][0]
        x0, y0 = g[0][1]["x"], g[0][1]["y"]
        s = escala if g[0][1]["w"] < 30 else 1.25          # elementos grandes: zoom más suave
        prev = kf[-1][0] / FPS
        ini = max(a - 0.6, prev + 0.2)
        kf.append([round(ini * FPS), 1, x0, y0])
        kf.append([round((ini + 0.5) * FPS), s, x0, y0])
        for ts, c in g[1:]:
            kf.append([round((ts - 0.35) * FPS), s, c["x"], c["y"]])
        fin = g[-1][0] + 1.4
        kf.append([round(fin * FPS), s, g[-1][1]["x"], g[-1][1]["y"]])
        kf.append([round((fin + 0.7) * FPS), 1, g[-1][1]["x"], g[-1][1]["y"]])
    # orden y monotonía
    out = []
    for k in sorted(kf, key=lambda x: x[0]):
        if out and k[0] <= out[-1][0]:
            k[0] = out[-1][0] + 1
        out.append(k)
    return out


def srt_t(s):
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s_, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s_:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trabajo")
    ap.add_argument("--hasta", type=int, help="solo los N primeros puntos (avance)")
    ap.add_argument("--sin-zoom", action="store_true")
    ap.add_argument("--sin-sfx", action="store_true")
    a = ap.parse_args()
    T = Path(a.trabajo).resolve()
    R = T / "remotion"
    for d in ("src", "public/rec", "public/audio", "public/img", "public/sfx"):
        (R / d).mkdir(parents=True, exist_ok=True)
    (T / "salida").mkdir(exist_ok=True)
    cfg = json.loads((T / "video.json").read_text(encoding="utf-8"))
    M = json.loads((T / "mejoras.json").read_text(encoding="utf-8"))
    G = json.loads((T / "guiones.json").read_text(encoding="utf-8")) if (T / "guiones.json").exists() else {"puntos": []}
    lang = cfg.get("idioma", "fr")
    tx = dict(TEXTOS.get(lang, TEXTOS["fr"]), **cfg.get("textos", {}))
    tx["intro_desde"] = tx["intro_desde"].format(desde=cfg.get("desde", ""))
    tx["outro_enlace"] = cfg.get("guia_url", "").replace("https://", "")
    if not cfg.get("guia_url"):
        tx["outro_kicker"], tx["outro_titulo"] = "", tx["outro_sin_guia"]
    cli = cfg.get("cliente", {})
    zoom_on = cfg.get("zoom", True) and not a.sin_zoom
    sfx_on = cfg.get("sfx", True) and not a.sin_sfx

    # logos
    logos = {"empresa": []}
    if cli.get("logo"):
        p = (T / cli["logo"])
        shutil.copyfile(p, R / "public" / "img" / ("cliente" + p.suffix))
        logos["cliente"] = "img/cliente" + p.suffix
    for k, l in enumerate(cfg.get("empresa_logos", [])):
        p = T / l
        shutil.copyfile(p, R / "public" / "img" / f"empresa{k}{p.suffix}")
        logos["empresa"].append(f"img/empresa{k}{p.suffix}")

    # sonidos
    sonidos = {}
    if sfx_on:
        sj = T / "sonidos" / "sonidos.json"
        if not sj.exists():
            raise SystemExit("Faltan los sonidos: python sonidos.py preparar <carpeta> (o pon \"sfx\": false en video.json)")
        for n, info in json.loads(sj.read_text(encoding="utf-8")).items():
            shutil.copyfile(T / "sonidos" / info["fichero"], R / "public" / "sfx" / info["fichero"])
            sonidos[n] = (f"sfx/{info['fichero']}", info["volumen"])
    sfx = []

    def sonar(n, frame, vol=None):
        if n in sonidos and frame >= 0:
            sfx.append({"src": sonidos[n][0], "frame": int(frame), "vol": round(vol if vol is not None else sonidos[n][1], 3)})

    musica = None
    if cfg.get("musica", "auto") != "no":
        from sonidos import musica as buscar_musica
        mp = buscar_musica(T, cfg.get("musica", "auto"))
        if mp:
            shutil.copyfile(mp, R / "public" / "audio" / ("musica" + mp.suffix))
            musica = "audio/musica" + mp.suffix

    guion = {p["id"]: p for p in G.get("puntos", [])}
    zonas = {z["id"]: z for z in M["zonas"]}
    segs, srt, t = [], [], 0.0

    def voz(nom):
        mp3 = T / "audio" / f"{nom}.mp3"
        if not mp3.exists():
            return None, None
        shutil.copyfile(mp3, R / "public" / "audio" / f"{nom}.mp3")
        al = json.loads((T / "audio" / f"{nom}.json").read_text(encoding="utf-8"))["alignment"]
        return al, al["character_end_times_seconds"][-1]

    # intro
    al, d = voz("intro")
    lead = 1.6
    L = round(((lead + d + 1.4) if al else 6.5) * FPS)
    seg = {"type": "intro", "frames": L}
    if al:
        cs = cues_voz(al, lead)
        seg.update(voice="audio/intro.mp3", voiceFrom=round(lead * FPS), cues=[dict(c, start=round(c["start"] * FPS), end=round(c["end"] * FPS)) for c in cs])
        srt += cs
    segs.append(seg)
    sonar("intro", 2)
    t += L / FPS

    zona, n_pt, faltan = None, 0, []
    items = M["items"][: a.hasta] if a.hasta else M["items"]
    for num, it in enumerate(M["items"], 1):
        if it not in items:
            break
        nom = it["id"]
        if not (T / "rec" / f"{nom}.mp4").exists():
            faltan.append(nom)
            continue
        txt = it.get(lang) or it.get("es") or {}
        z = (zonas.get(it["z"], {}).get(lang) or [it["z"], ""])
        if z[0] != zona:
            zona = z[0]
            ZL = round(2.2 * FPS)
            segs.append({"type": "zone", "frames": ZL, "zone": zona, "sub": z[1] if len(z) > 1 else "", "kicker": tx["kicker"]})
            sonar("whoosh", t * FPS)
            t += ZL / FPS
        shutil.copyfile(T / "rec" / f"{nom}.mp4", R / "public" / "rec" / f"{nom}.mp4")
        meta = json.loads((T / "rec" / f"{nom}.json").read_text(encoding="utf-8"))
        marks = [(l, x) for l, x in meta.get("marks", [])]
        trim = max(0.0, (marks[0][1] if marks else 0) - 1.0)      # saltar la carga inicial
        vd = dur(T / "rec" / f"{nom}.mp4") - trim
        im0, im1 = imagenes_bornes(T, R, nom, trim)
        al, d = voz(nom)
        if al:                                                   # ---- punto con voz
            lead, tail, hold = 1.2, 1.2, 0.0
            seg_s = max(lead + d + tail, vd / 1.3)               # nunca cortar una acción grabada
            rate = min(1.3, max(1.0, vd / seg_s))                # nunca a cámara lenta: imagen fija al final si sobra voz
            cs = cues_voz(al, lead)
            seg = {"voice": f"audio/{nom}.mp3", "voiceFrom": round(lead * FPS)}
        else:                                                    # ---- punto sin voz: subtítulos = pasos
            hold = 2.6
            rate = 1.0 if vd < 32 else min(1.3, vd / 32)
            pasos = txt.get("s", []) or [txt.get("h", "") or txt.get("n", "")]
            lect = sum(max(2.6, len(e) / 15) for e in pasos)
            seg_s = hold + max(vd / rate, lect) + 1.2
            smarks = [x for l, x in marks if re.fullmatch(r"s\d+", l)]
            deb = []
            for i in range(len(pasos)):
                if i < len(smarks):
                    x = hold + max(0.0, (smarks[i] - trim) / rate) - 0.3
                else:
                    prev = deb[-1] if deb else hold
                    x = prev + (seg_s - 0.6 - prev) / (len(pasos) - i + 1)
                deb.append(max(x, (deb[-1] + max(2.6, len(pasos[i - 1]) / 15)) if deb else hold))
            seg_s = max(seg_s, deb[-1] + max(2.6, len(pasos[-1]) / 15) + 0.8)
            cs = cues_pasos(pasos, deb, seg_s - 0.5)
            seg = {"muet": True}
        L = round(seg_s * FPS)
        n_pt += 1
        seg.update({"type": "point", "frames": L, "n": num, "im0": im0, "im1": im1, "titre": (guion.get(nom) or {}).get("titulo") or txt.get("n", nom),
                    "sous": txt.get("h", ""), "zone": zona, "video": f"rec/{nom}.mp4", "videoDur": vd, "trim": round(trim * FPS),
                    "rate": round(rate, 4), "mobile": bool(meta.get("mobile")), "hold": round(hold * FPS),
                    "cues": [dict(c, start=round(c["start"] * FPS), end=round(c["end"] * FPS)) for c in cs]})
        vid_s = vd / rate
        if zoom_on and not meta.get("mobile"):
            seg["zoom"] = zoom_kf(meta.get("clicks", []), hold, trim, rate, vid_s)
        segs.append(seg)
        sonar("pop", t * FPS + 3)
        for c in meta.get("clicks", []):
            ts = hold + (c["t"] - trim) / rate
            if 0 < ts < hold + vid_s and c.get("tipo", "clic") == "clic":
                sonar("clic", (t + ts) * FPS - 1)
        for ty in meta.get("typing", []):
            ts = hold + (ty["t"] - trim) / rate
            if 0 < ts < hold + vid_s:
                sonar("teclas", (t + ts) * FPS)
        for c in cs:
            srt.append(dict(c, start=c["start"] + t, end=c["end"] + t))
        t += L / FPS

    # cierre
    al, d = voz("outro")
    lead = 0.8
    L = round(((lead + d + 2.2) if al else 5.0) * FPS)
    seg = {"type": "outro", "frames": L}
    if al:
        cs = cues_voz(al, lead)
        seg.update(voice="audio/outro.mp3", voiceFrom=round(lead * FPS), cues=[dict(c, start=round(c["start"] * FPS), end=round(c["end"] * FPS)) for c in cs])
        srt += [dict(c, start=c["start"] + t, end=c["end"] + t) for c in cs]
    segs.append(seg)
    sonar("whoosh", t * FPS)
    t += L / FPS

    total = sum(s["frames"] for s in segs)
    m = {"fps": FPS, "segments": segs, "total": total, "tema": tema(cli.get("color", "#0052b7"), cfg.get("fuente", "Open Sans")),
         "textos": tx, "logos": logos, "sfx": sorted(sfx, key=lambda x: x["frame"]), "musica": musica}
    (R / "src" / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(T / "salida" / f"video_{lang}.srt", "w", encoding="utf-8") as f:
        for i, c in enumerate(srt, 1):
            f.write(f"{i}\n{srt_t(c['start'])} --> {srt_t(c['end'])}\n{c['text']}\n\n")
    tt = 0.0
    for sg in segs:   # resumen para elegir los tiempos de render.py fotos
        z = [round(tt + k[0] / FPS, 1) for k in (sg.get("zoom") or []) if k[1] > 1.01][:3]
        print(f"  {tt:6.1f} s  {sg['type']:6} {(sg.get('titre') or sg.get('zone') or '')[:48]}" + (f"  · zoom {z}" if z else "") + ("  · voz" if sg.get("voice") else ""))
        tt += sg["frames"] / FPS
    con_voz = sum(1 for s in segs if s["type"] == "point" and s.get("voice"))
    mm, ss = divmod(round(t), 60)
    print(f"Manifest: {n_pt} puntos ({con_voz} con voz, {n_pt - con_voz} sin voz) · {len(sfx)} sonidos · música: {'sí' if musica else 'no'} · {mm} min {ss:02d} s")
    if cfg.get("duracion_objetivo") and abs(t - cfg["duracion_objetivo"]) > 0.15 * cfg["duracion_objetivo"]:
        print(f"AVISO: dura {round(t)} s y el objetivo era {cfg['duracion_objetivo']} s: ajusta guiones (voz) o el número de puntos")
    if faltan:
        print(f"AVISO: sin grabación, fuera del vídeo: {', '.join(faltan)}")


if __name__ == "__main__":
    main()
