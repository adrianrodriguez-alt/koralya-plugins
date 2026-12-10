"""Monta y renderiza el vídeo con Remotion (1920×1080, 30 i/s, H.264).

python render.py preparar <carpeta>                      # copia la plantilla Remotion e instala dependencias (1.ª vez)
python render.py avance   <carpeta> [--segundos 40] [--desde 0]   # un tramo en calidad final, para revisar
python render.py fotos    <carpeta> --tiempos 3,12,30     # fotogramas sueltos (PNG) para mirarlos
python render.py final    <carpeta> [--crf 17]            # vídeo completo + audio normalizado (−16 LUFS)
python render.py paquete  <carpeta>                      # zip para renderizar en otro PC (sin node_modules ni claves)

Antes: manifest.py <carpeta>. Remotion tarda: en un PC normal ~3-6 min por minuto de vídeo;
en un servidor de 2 núcleos, HORAS → allí solo avances cortos y el final en el PC de la persona (paquete).
Licencia de Remotion: gratuita para empresas de hasta 3 personas; si no, hace falta licencia de empresa (remotion.pro).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rec_lib import ffmpeg  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

PLANTILLA = Path(__file__).resolve().parent.parent / "assets" / "remotion"


def npx():
    exe = shutil.which("npx") or shutil.which("npx.cmd")
    if not exe:
        raise SystemExit("Falta Node.js (18 o superior): https://nodejs.org")
    return exe


def preparar(T):
    R = T / "remotion"
    (R / "src").mkdir(parents=True, exist_ok=True)
    for f in ("package.json", "tsconfig.json"):
        shutil.copyfile(PLANTILLA / f, R / f)
    for f in ("index.ts", "Root.tsx", "Demo.tsx"):
        shutil.copyfile(PLANTILLA / "src" / f, R / "src" / f)
    if not (R / "src" / "manifest.json").exists():
        (R / "src" / "manifest.json").write_text('{"segments": [], "total": 30}', encoding="utf-8")
    if not (R / "node_modules" / "remotion").exists():
        print("Instalando Remotion (1-3 min, solo la primera vez)…")
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=R, check=True)
    print(f"Remotion listo en {R}")
    return R


def manifest_total(R):
    return json.loads((R / "src" / "manifest.json").read_text(encoding="utf-8"))["total"]


def render(R, salida, frames=None, crf=17, extra=()):
    cmd = [npx(), "remotion", "render", "src/index.ts", "Demo", str(salida), "--crf", str(crf), "--log", "warn"]
    if frames:
        cmd.append(f"--frames={frames[0]}-{frames[1]}")
    cmd += list(extra)
    print(" ".join(cmd[1:]))
    subprocess.run(cmd, cwd=R, check=True)


def loudnorm(src, dst):
    FF = ffmpeg()
    r = subprocess.run([FF, "-hide_banner", "-i", str(src), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True)
    j = json.loads(re.findall(r"\{[^{}]*\}", r.stderr)[-1])
    af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-c:v", "copy", "-af", af, "-ar", "48000",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)], check=True)
    print(f"audio: {j['input_i']} LUFS → −16 LUFS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=("preparar", "avance", "fotos", "final", "paquete"))
    ap.add_argument("trabajo")
    ap.add_argument("--segundos", type=float, default=40)
    ap.add_argument("--desde", type=float, default=0)
    ap.add_argument("--tiempos", default="3,12,30")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--concurrency")
    a = ap.parse_args()
    T = Path(a.trabajo).resolve()
    (T / "salida").mkdir(exist_ok=True)
    cfg = json.loads((T / "video.json").read_text(encoding="utf-8"))
    lang = cfg.get("idioma", "fr")
    extra = ["--concurrency", a.concurrency] if a.concurrency else []
    if a.accion == "preparar":
        preparar(T)
        return
    R = T / "remotion"
    if not (R / "node_modules" / "remotion").exists():
        R = preparar(T)
    else:  # la plantilla puede haberse actualizado: se copia siempre (el manifest no se toca)
        for f in ("index.ts", "Root.tsx", "Demo.tsx"):
            shutil.copyfile(PLANTILLA / "src" / f, R / "src" / f)
    total = manifest_total(R)
    if a.accion == "avance":
        f0 = int(a.desde * 30)
        f1 = min(total - 1, f0 + int(a.segundos * 30))
        out = T / "salida" / f"avance_{lang}.mp4"
        render(R, out, (f0, f1), a.crf, extra)
        print(f"Avance: {out} ({(f1 - f0) / 30:.0f} s de {total / 30:.0f} s). Míralo y saca fotogramas con `render.py fotos`.")
    elif a.accion == "fotos":
        for s in a.tiempos.split(","):
            fr = min(total - 1, int(float(s) * 30))
            out = T / "salida" / f"foto_{float(s):05.1f}s.png"
            subprocess.run([npx(), "remotion", "still", "src/index.ts", "Demo", str(out), f"--frame={fr}", "--log", "warn"], cwd=R, check=True)
            print(out)
    elif a.accion == "final":
        raw = T / "salida" / f"video_{lang}_raw.mp4"
        fin = T / "salida" / f"video_{lang}.mp4"
        render(R, raw, None, a.crf, extra)
        loudnorm(raw, fin)
        raw.unlink(missing_ok=True)
        mb = fin.stat().st_size / 1e6
        print(f"Vídeo: {fin} · {total / 30 / 60:.1f} min · {mb:.0f} MB")
    elif a.accion == "paquete":
        z = T / "salida" / f"video_render_{lang}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in R.rglob("*"):
                rel = p.relative_to(R)
                if p.is_file() and "node_modules" not in rel.parts and not rel.name.startswith(".eleven") and rel.parts[0] != "out":
                    zf.write(p, Path("video_render") / rel)
            for extra_f in (T / "salida" / f"video_{lang}.srt", T / "guiones.json"):
                if extra_f.exists():
                    zf.write(extra_f, Path("video_render") / extra_f.name)
            zf.writestr("video_render/LEEME.txt", LEEME.format(lang=lang))
        print(f"Paquete: {z} ({z.stat().st_size / 1e6:.0f} MB). No lleva node_modules ni claves. Añádelo a .gitignore si está en un repo.")


LEEME = """VÍDEO DE NOVEDADES — CÓMO RENDERIZARLO EN TU ORDENADOR

1. Instala Node.js 20 LTS (https://nodejs.org) y comprueba en una terminal:  node -v
2. Abre una terminal en esta carpeta (video_render) e instala las librerías (una vez, 1-2 min):
       npm install
3. Renderiza:
       npx remotion render src/index.ts Demo salida/video_{lang}.mp4 --crf 17
   La primera vez Remotion descarga su navegador (~100 MB). Tarda de 3 a 6 min por minuto de vídeo.
   Si el ordenador va muy lento, añade  --concurrency 2  al final. Si se corta, vuelve a lanzar el mismo comando.
4. Para previsualizar sin renderizar:  npx remotion studio   (se abre en el navegador; Ctrl+C para cerrar)

Todo lo que se ve son datos ficticios de la demo. No hay ninguna clave ni contraseña en esta carpeta.
"""


if __name__ == "__main__":
    main()
