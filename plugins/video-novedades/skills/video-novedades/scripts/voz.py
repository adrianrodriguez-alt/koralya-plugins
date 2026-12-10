"""Voz en off con ElevenLabs (OPCIONAL). Sin clave, el vídeo se hace igual: puntos sin voz, con subtítulos de los pasos.

python voz.py estado   <carpeta>                       # ¿hay clave? saldo de caracteres
python voz.py voces    <carpeta> [--idioma fr]         # narradores nativos del idioma (biblioteca compartida)
python voz.py muestras <carpeta> --voces id1,id2,id3 [--texto "…"]   # misma frase con 2-3 voces, para elegir
python voz.py generar  <carpeta> [--limite 8000]       # intro, cada punto y cierre según guiones.json

La clave NO se pega en el chat ni va al repositorio. Se busca en: variable ELEVENLABS_API_KEY,
<carpeta>/.eleven.env, o ~/.koralya/eleven.env (línea ELEVENLABS_API_KEY=…). Voz y modelo en el mismo fichero:
ELEVENLABS_VOICE_ID=…  ELEVENLABS_MODEL_ID=eleven_multilingual_v2 (o eleven_v3).
Cada audio guardado no se vuelve a pedir (no se paga dos veces). audio/ledger.json lleva lo gastado.
"""
import argparse
import base64
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sonidos import clave_eleven  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

API = "https://api.elevenlabs.io/v1"
COMO_PONER_CLAVE = """Sin clave de ElevenLabs: el vídeo se hace igual, con los puntos SIN voz (subtítulos con los pasos de la guía).
Para añadir la voz (ahora o más tarde, sin volver a grabar):
  1. Crea el fichero ~/.koralya/eleven.env (o <carpeta del vídeo>/.eleven.env) con una línea:
       ELEVENLABS_API_KEY=<tu clave>
     (Windows: C:\\Users\\<usuario>\\.koralya\\eleven.env). No la pegues en el chat.
  2. Dime « ya está la clave » y genero las voces."""


def env(trabajo, k, defecto=None):
    if os.environ.get(k):
        return os.environ[k]
    for f in (Path(trabajo) / ".eleven.env", Path.home() / ".koralya" / "eleven.env"):
        if f.exists():
            for l in f.read_text(encoding="utf-8").splitlines():
                if l.strip().startswith(k + "="):
                    return l.split("=", 1)[1].strip()
    return defecto


def _clave(trabajo):
    c = clave_eleven(trabajo)
    if not c:
        print(COMO_PONER_CLAVE)
        sys.exit(2)
    return c


def saldo(clave):
    r = requests.get(f"{API}/user/subscription", headers={"xi-api-key": clave}, timeout=30)
    r.raise_for_status()
    d = r.json()
    return d.get("character_limit", 0) - d.get("character_count", 0), d


def tts(trabajo, nom, texto, limite, voz=None, modelo=None, idioma=None, force=False):
    T = Path(trabajo)
    (T / "audio").mkdir(exist_ok=True)
    out, al = T / "audio" / f"{nom}.mp3", T / "audio" / f"{nom}.json"
    if out.exists() and al.exists() and not force:
        return out
    ledger_p = T / "audio" / "ledger.json"
    L = json.loads(ledger_p.read_text(encoding="utf-8")) if ledger_p.exists() else {"total": 0, "items": []}
    if L["total"] + len(texto) > limite:
        raise SystemExit(f"PRESUPUESTO: {L['total']} + {len(texto)} > {limite} caracteres. Acorta guiones o sube --limite.")
    voz = voz or env(trabajo, "ELEVENLABS_VOICE_ID")
    if not voz:
        raise SystemExit("Falta ELEVENLABS_VOICE_ID: elige una voz NATIVA del idioma con `voz.py voces` y `voz.py muestras`.")
    modelo = modelo or env(trabajo, "ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    r = requests.post(f"{API}/text-to-speech/{voz}/with-timestamps?output_format=mp3_44100_128",
                      headers={"xi-api-key": _clave(trabajo), "Content-Type": "application/json"},
                      json={"text": texto, "model_id": modelo, "language_code": idioma,
                            "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True}},
                      timeout=180)
    L["total"] += len(texto)
    L["items"].append({"nom": nom, "chars": len(texto), "model": modelo, "status": r.status_code})
    ledger_p.write_text(json.dumps(L, indent=1), encoding="utf-8")
    if not r.ok:
        raise SystemExit(f"TTS {nom}: {r.status_code} {r.text[:200]}")
    d = r.json()
    out.write_bytes(base64.b64decode(d["audio_base64"]))
    al.write_text(json.dumps({"texte": texto, "alignment": d.get("normalized_alignment") or d.get("alignment"), "model": modelo},
                             ensure_ascii=False), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=("estado", "voces", "muestras", "generar"))
    ap.add_argument("trabajo")
    ap.add_argument("--idioma")
    ap.add_argument("--voces")
    ap.add_argument("--texto")
    ap.add_argument("--limite", type=int)
    ap.add_argument("--solo")
    a = ap.parse_args()
    T = Path(a.trabajo).resolve()
    cfg = json.loads((T / "video.json").read_text(encoding="utf-8")) if (T / "video.json").exists() else {}
    idioma = a.idioma or cfg.get("idioma", "fr")

    if a.accion == "estado":
        c = clave_eleven(T)
        if not c:
            print(COMO_PONER_CLAVE)
            return
        s, d = saldo(c)
        print(f"Clave: sí · saldo: {s} caracteres (plan {d.get('tier')}) · voz: {env(T, 'ELEVENLABS_VOICE_ID', 'sin elegir')}")
        return
    clave = _clave(T)
    if a.accion == "voces":
        r = requests.get(f"{API}/shared-voices", headers={"xi-api-key": clave},
                         params={"language": idioma, "use_cases": "narrative_story", "page_size": 30, "sort": "usage_character_count_1y"}, timeout=30)
        r.raise_for_status()
        for v in r.json().get("voices", [])[:15]:
            print(f"{v['voice_id']}  {v.get('name', '')[:28]:28} {v.get('gender', '')[:6]:6} {v.get('accent', '')[:14]:14} {(v.get('description') or '')[:60]}")
        print("Elige 2-3 y genera muestras: voz.py muestras <carpeta> --voces id1,id2,id3")
    elif a.accion == "muestras":
        texto = a.texto or {"fr": "Voici les améliorations apportées à la plateforme depuis la dernière réunion.",
                            "es": "Estas son las mejoras de la plataforma desde la última reunión.",
                            "en": "Here are the improvements made to the platform since our last meeting."}.get(idioma)
        for v in a.voces.split(","):
            p = tts(T, f"muestra_{v}", texto, a.limite or 10**6, voz=v, idioma=idioma, force=False)
            print(f"muestra: {p}")
        print("Escúchalas y pon la elegida en el .eleven.env: ELEVENLABS_VOICE_ID=…")
    elif a.accion == "generar":
        g = json.loads((T / "guiones.json").read_text(encoding="utf-8"))
        limite = a.limite or int(cfg.get("limite_caracteres", 8000))
        lotes = [("intro", g["intro"])] + [(p["id"], p["texto"]) for p in g["puntos"]] + [("outro", g["outro"])]
        if a.solo:
            lotes = [x for x in lotes if x[0] in a.solo.split(",")]
        s, _ = saldo(clave)
        falta = sum(len(t) for n, t in lotes if not (T / "audio" / f"{n}.mp3").exists())
        print(f"Saldo {s} caracteres · esta tanda necesita {falta}")
        if falta > s:
            raise SystemExit("No hay saldo suficiente: acorta guiones o genera por partes (--solo).")
        for n, t in lotes:
            tts(T, n, t, limite, idioma=idioma)
            print(f"voz {n}: {len(t)} caracteres")
        print(f"Saldo final: {saldo(clave)[0]} caracteres")


if __name__ == "__main__":
    main()
