"""Biblioteca de efectos de sonido y música del vídeo. Un sonido se genera UNA vez y se reutiliza siempre.

python sonidos.py preparar <carpeta del vídeo>      # deja en <carpeta>/sonidos/ todos los del catálogo
python sonidos.py lista                            # catálogo y de dónde saldría cada uno

Orden de búsqueda de cada sonido (el primero que exista gana):
  1. <carpeta del vídeo>/sonidos/<nombre>.(mp3|wav)   — los propios del proyecto
  2. biblioteca del equipo: $KORALYA_SONIDOS_DIR, o ~/.koralya/sonidos/   (caché compartida en el equipo)
     (cuando Koralya tenga su biblioteca de sonidos, Claude los descarga aquí desde el conector; ver references/sonido.md)
  3. ElevenLabs « sound generation », si hay clave → se guarda en la biblioteca del equipo (no se vuelve a pagar)
  4. sintetizado aquí mismo (numpy), discreto y siempre disponible → también se guarda
La música no se sintetiza: o un fichero propio, o ElevenLabs Music si hay clave y se pide, o sin música.
"""
import json
import os
import shutil
import sys
import wave
from pathlib import Path

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

SR = 44100
CATALOGO = {
    # nombre: (prompt para ElevenLabs, duración s, volumen en el vídeo)
    "clic": ("soft subtle UI mouse click, clean, short, no reverb", 0.5, 0.35),
    "whoosh": ("soft airy whoosh transition, gentle, corporate video, short", 1.0, 0.30),
    "pop": ("soft UI pop, title card appearing, gentle, warm", 0.6, 0.30),
    "intro": ("short warm corporate logo sting, soft piano and pad, gentle, 3 seconds", 3.0, 0.45),
    "teclas": ("soft laptop keyboard typing, few keys, quiet, close", 1.5, 0.22),
}
MUSICA_PROMPT = "calm modern corporate background music, soft piano and light percussion, positive, no vocals, steady, loopable"


def biblioteca():
    d = Path(os.environ.get("KORALYA_SONIDOS_DIR") or Path.home() / ".koralya" / "sonidos")
    d.mkdir(parents=True, exist_ok=True)
    return d


def clave_eleven(trabajo=None):
    """La clave de ElevenLabs nunca se pide en el chat ni va en el repositorio. Se busca en este orden."""
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    for f in ([Path(trabajo) / ".eleven.env"] if trabajo else []) + [Path.home() / ".koralya" / "eleven.env"]:
        if f.exists():
            for l in f.read_text(encoding="utf-8").splitlines():
                if l.strip().startswith("ELEVENLABS_API_KEY="):
                    return l.split("=", 1)[1].strip()
    return None


# ---------- síntesis (reserva) ----------
def _env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    e[-nr:] *= np.exp(-np.linspace(0, 6, nr))
    return e


def _sint(nombre):
    rng = np.random.default_rng(7)
    if nombre == "clic":
        n = int(0.06 * SR)
        t = np.arange(n) / SR
        x = 0.6 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 90) + 0.25 * rng.standard_normal(n) * np.exp(-t * 160)
    elif nombre == "whoosh":
        n = int(0.9 * SR)
        noise = rng.standard_normal(n)
        k = np.linspace(0.02, 0.35, n) ** 2 * 0.25 + 0.002                # filtro paso bajo que se abre
        y = np.zeros(n)
        for i in range(1, n):
            y[i] = y[i - 1] + k[i] * (noise[i] - y[i - 1])
        x = y * np.sin(np.linspace(0, np.pi, n)) ** 1.5 * 2.2
    elif nombre == "pop":
        n = int(0.18 * SR)
        t = np.arange(n) / SR
        f = 520 + 380 * np.exp(-t * 30)
        x = 0.7 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22)
    elif nombre == "intro":
        n = int(2.8 * SR)
        t = np.arange(n) / SR
        x = np.zeros(n)
        for f0, a in ((261.6, 1), (329.6, .8), (392.0, .7), (523.3, .45)):          # acorde de do mayor suave
            x += a * (np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(4 * np.pi * f0 * t)) * np.exp(-t * 1.3)
        x *= _env(n, 0.02, 1.2) * 0.18
    elif nombre == "teclas":
        n = int(1.4 * SR)
        x = np.zeros(n)
        for k in range(9):
            p = int((0.05 + k * 0.14 + rng.uniform(-0.02, 0.02)) * SR)
            m = int(0.025 * SR)
            tt = np.arange(m) / SR
            x[p:p + m] += 0.35 * rng.standard_normal(m) * np.exp(-tt * 260)
    else:
        raise KeyError(nombre)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.8
    return x


def _wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _eleven_sfx(nombre, clave, destino):
    import requests
    prompt, dur, _ = CATALOGO[nombre]
    r = requests.post("https://api.elevenlabs.io/v1/sound-generation", headers={"xi-api-key": clave},
                      json={"text": prompt, "duration_seconds": max(0.5, dur), "prompt_influence": 0.6}, timeout=120)
    if not r.ok:
        print(f"AVISO: ElevenLabs no ha generado « {nombre} » ({r.status_code}); se usa el sintetizado")
        return None
    destino.write_bytes(r.content)
    return destino


def obtener(nombre, trabajo=None, usar_eleven=True):
    """Ruta de un sonido del catálogo según el orden de búsqueda. Devuelve (ruta, origen)."""
    for d, origen in (((Path(trabajo) / "sonidos") if trabajo else None, "proyecto"), (biblioteca(), "biblioteca")):
        if d:
            for ext in (".mp3", ".wav"):
                if (d / (nombre + ext)).exists():
                    return d / (nombre + ext), origen
    clave = clave_eleven(trabajo) if usar_eleven else None
    if clave:
        p = _eleven_sfx(nombre, clave, biblioteca() / f"{nombre}.mp3")
        if p:
            return p, "elevenlabs (guardado en la biblioteca)"
    p = biblioteca() / f"{nombre}.wav"
    _wav(p, _sint(nombre))
    return p, "sintetizado (guardado en la biblioteca)"


def musica(trabajo, modo="auto"):
    """modo: 'no' | 'auto' (fichero propio o de la biblioteca; si no, sin música) | 'eleven' (generar con ElevenLabs)
    | ruta a un fichero. Devuelve la ruta o None."""
    if modo == "no":
        return None
    if modo not in ("auto", "eleven"):
        return Path(modo) if Path(modo).exists() else None
    for d in (Path(trabajo) / "sonidos", biblioteca()):
        for ext in (".mp3", ".wav"):
            if (d / ("musica" + ext)).exists():
                return d / ("musica" + ext)
    if modo == "eleven":
        clave = clave_eleven(trabajo)
        if not clave:
            print("AVISO: sin clave de ElevenLabs no se genera música; el vídeo va sin música")
            return None
        import requests
        r = requests.post("https://api.elevenlabs.io/v1/music", headers={"xi-api-key": clave},
                          json={"prompt": MUSICA_PROMPT, "music_length_ms": 60000}, timeout=300)
        if r.ok:
            p = biblioteca() / "musica.mp3"
            p.write_bytes(r.content)
            return p
        print(f"AVISO: ElevenLabs Music respondió {r.status_code}; el vídeo va sin música (mejor sin música que con música mala)")
    return None


def preparar(trabajo, usar_eleven=True):
    d = Path(trabajo) / "sonidos"
    d.mkdir(parents=True, exist_ok=True)
    res = {}
    for n in CATALOGO:
        p, origen = obtener(n, trabajo, usar_eleven)
        if p.parent != d:
            shutil.copyfile(p, d / p.name)
        res[n] = {"fichero": p.name, "origen": origen, "volumen": CATALOGO[n][2]}
        print(f"{n:8} ← {origen}")
    (d / "sonidos.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "preparar":
        preparar(sys.argv[2], usar_eleven="--sin-eleven" not in sys.argv)
    elif len(sys.argv) >= 2 and sys.argv[1] == "lista":
        for n, (p, d, v) in CATALOGO.items():
            print(f"{n:8} {d:>4.1f} s  vol {v}  « {p} »")
        print("biblioteca:", biblioteca(), "· clave ElevenLabs:", "sí" if clave_eleven() else "no")
    else:
        sys.exit(__doc__)
