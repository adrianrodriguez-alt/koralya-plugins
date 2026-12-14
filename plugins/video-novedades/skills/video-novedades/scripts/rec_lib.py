"""Grabador de la demo: Playwright + cursor visible + onda en cada clic, a 1920×1080 nítido.

Uso (un script por punto, o grabar.py con un guion JSON):
    import sys; sys.path.insert(0, r"<skill>/scripts")
    from rec_lib import Rec
    r = Rec("m606", trabajo=r"<carpeta del vídeo>")      # lee <trabajo>/video.json
    r.goto("/projets/"); r.mark("s1")                     # marca = inicio del paso 1 (subtítulos sin voz)
    r.click("text=Maison à marquer"); r.mark("s2")
    r.type("#id_titre", "Projet démo")
    print(r.close())                                      # → rec/m606.mp4 + rec/m606.json

video.json (lo relevante aquí):
    "base_url": "https://<demo>",
    "cookie": {"nombre": "<slug>_demo_session", "fichero": "rec/session.txt"}   # cookie de agente de copia-demo, o bien
    "login": {"url": "/accounts/login/", "usuario": "…", "clave": "…", "clics": [], "sel_usuario": …, "sel_clave": …, "sel_entrar": …},
    "ocultar": [".pwa-hint"],  (la banda #koralya-demo-bande se oculta siempre)   "locale": "fr-FR"
rec/<id>.json guarda: marcas, clics (posición en % del viewport, para el zoom y los sonidos), tecleos, errores JS y duración.
"""
import base64
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consola de Windows (cp1252)

CHROMES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]
LOGIN = {"url": "/accounts/login/",
         "sel_usuario": "input[name=username], input[name=email], input[type=email], #id_username, #id_login",
         "sel_clave": "input[type=password]", "sel_entrar": "button[type=submit], input[type=submit]"}


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        exe = shutil.which("ffmpeg")
        if not exe:
            raise SystemExit("Falta ffmpeg: `pip install imageio-ffmpeg`.")
        return exe


def cursor_js(ocultar, color):
    css = (",".join(ocultar) + "{display:none!important}") if ocultar else ""
    return r"""
(() => {
  if (window.__kCur) return; window.__kCur = 1;
  const add = () => {
    if (!document.body) return setTimeout(add, 30);
    const c = document.createElement('div'); c.id='__cur';
    c.style.cssText='position:fixed;left:0;top:0;width:26px;height:26px;z-index:2147483647;pointer-events:none;transform:translate(-3px,-2px)';
    c.innerHTML='<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2 L4 20 L9 15 L12.5 22 L15.5 20.5 L12 13.8 L19 13.8 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.body.appendChild(c);
    const st=document.createElement('style'); st.textContent=%s + ' @keyframes __rip{from{transform:translate(-50%%,-50%%) scale(.3);opacity:.9}to{transform:translate(-50%%,-50%%) scale(1.6);opacity:0}}';
    document.head.appendChild(st);
    const pos = JSON.parse(sessionStorage.getItem('__curpos')||'[720,405]');
    c.style.left=pos[0]+'px'; c.style.top=pos[1]+'px';
    document.addEventListener('mousemove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; sessionStorage.setItem('__curpos', JSON.stringify([e.clientX,e.clientY])); }, true);
    // las ventanas <dialog> abiertas van en una capa superior: el cursor se mete dentro para seguir viéndose
    const capa = () => { const d = [...document.querySelectorAll('dialog[open]')].pop(); return d || document.body; };
    setInterval(() => { const p = capa(); if (c.parentNode !== p) p.appendChild(c); }, 40);
    document.addEventListener('mousedown', e => {
      const r=document.createElement('div');
      r.style.cssText=`position:fixed;left:${e.clientX}px;top:${e.clientY}px;width:46px;height:46px;border-radius:50%%;border:3px solid %s;background:%s2e;z-index:2147483646;pointer-events:none;animation:__rip .55s ease-out forwards`;
      capa().appendChild(r); setTimeout(()=>r.remove(),650);
    }, true);
  };
  add();
})();
""" % (json.dumps(css), color, color)


def cargar_config(trabajo):
    p = Path(trabajo) / "video.json"
    if not p.exists():
        raise SystemExit(f"No existe {p}: créalo antes (ver references/grabacion.md).")
    return json.loads(p.read_text(encoding="utf-8"))


class Rec:
    def __init__(self, nom, trabajo=None, mobile=False, headless=True):
        self.T = Path(trabajo or os.environ.get("KIT_VIDEO_DIR") or Path.cwd()).resolve()
        cfg = cargar_config(self.T)
        self.base = cfg["base_url"].rstrip("/")
        self.nom = nom
        (self.T / "rec").mkdir(exist_ok=True)
        self.p = sync_playwright().start()
        loc = cfg.get("locale", "fr-FR")
        args = {"headless": headless, "args": ["--force-device-scale-factor=1", f"--lang={loc}"],
                "env": {**os.environ, "LANG": loc.replace("-", "_") + ".UTF-8", "LANGUAGE": loc[:2]}}
        try:
            self.b = self.p.chromium.launch(**args)
        except Exception:
            exe = os.environ.get("KIT_CHROMIUM") or next((c for c in CHROMES if os.path.exists(c)), None)
            if not exe:
                raise SystemExit("Sin Chromium: `python -m playwright install chromium`.")
            self.b = self.p.chromium.launch(executable_path=exe, **args)
        mobile = mobile or nom in set(cfg.get("movil", []))
        self.mobile = mobile
        vp = {"width": 390, "height": 844} if mobile else {"width": 1440, "height": 810}
        dsf = 2 if mobile else 4 / 3
        self.vp = vp
        self.size = {"width": int(vp["width"] * dsf), "height": int(vp["height"] * dsf)}
        self.ctx = self.b.new_context(viewport=vp, device_scale_factor=dsf, locale=loc, timezone_id=cfg.get("timezone", "Europe/Paris"),
                                      is_mobile=mobile, has_touch=mobile)
        if cfg.get("cookie"):
            ck = cfg["cookie"]
            valor = ck.get("valor") or (self.T / ck["fichero"]).read_text(encoding="utf-8").strip()
            self.ctx.add_cookies([{"name": ck["nombre"], "value": valor, "domain": urlparse(self.base).hostname, "path": "/"}])
        self.ocultar = list(dict.fromkeys(["#koralya-demo-bande", *cfg.get("ocultar", [])]))  # banda de copia-demo, siempre fuera del vídeo
        self.ctx.add_init_script(cursor_js(self.ocultar, (cfg.get("cliente") or {}).get("color", "#d67d22")))
        self.pg = self.ctx.new_page()
        if cfg.get("login") and not cfg.get("cookie"):
            self._login(dict(LOGIN, **cfg["login"]))
        # captura nítida a la resolución del dispositivo (screencast CDP), cadencia variable
        self.fdir = self.T / "rec" / f"frames_{nom}"
        self.fdir.mkdir(exist_ok=True)
        for f in self.fdir.glob("*.jpg"):
            f.unlink()
        self.frames = []
        self.cdp = self.ctx.new_cdp_session(self.pg)

        def _frame(ev):
            fn = self.fdir / f"{len(self.frames):06d}.jpg"
            fn.write_bytes(base64.b64decode(ev["data"]))
            self.frames.append((str(fn), time.time()))
            try:
                self.cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception:
                pass
        self.cdp.on("Page.screencastFrame", _frame)
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": self.size["width"],
                                                "maxHeight": self.size["height"], "everyNthFrame": 1})
        self.errs = []
        self.pg.on("pageerror", lambda e: self.errs.append(str(e)))
        self.pg.on("dialog", lambda d: (self.errs.append("NATIVA " + d.message), d.dismiss()))
        self.pg.on("response", lambda r: self.errs.append(f"HTTP {r.status} {r.url}") if r.status >= 400 and not r.url.endswith("favicon.ico") else None)
        self.t0 = time.time()
        self.marks, self.clicks, self.typing = [], [], []

    def _login(self, lg):
        pg = self.pg
        pg.goto(self.url(lg["url"]), wait_until="domcontentloaded")
        if lg.get("usuario"):
            pg.locator(lg["sel_usuario"]).first.fill(lg["usuario"])
        if lg.get("clave"):
            pg.locator(lg["sel_clave"]).first.fill(lg["clave"])
        for c in lg.get("clics", []):
            pg.locator(c).first.click()
        antes = pg.url
        pg.locator(lg["sel_entrar"]).first.click()
        pg.wait_for_url(lambda u: u != antes, timeout=30000)
        pg.wait_for_load_state("networkidle")

    def url(self, u):
        return u if u.startswith("http") else self.base + "/" + u.lstrip("/")

    def _t(self):
        return round(time.time() - self.t0, 2)

    def mark(self, label):
        self.marks.append((label, self._t()))

    def _ocultar(self):
        if self.ocultar:
            self.pg.evaluate("s => document.querySelectorAll(s).forEach(e => e.style.visibility = 'hidden')", ",".join(self.ocultar))

    def goto(self, url, wait=1.2):
        self.pg.goto(self.url(url))
        self.pg.wait_for_load_state("networkidle")
        self._ocultar()
        self.pause(wait)

    def pause(self, s):
        self.pg.wait_for_timeout(int(s * 1000))

    def _loc(self, loc):
        return self.pg.locator(loc).first if isinstance(loc, str) else loc

    def move(self, loc, dur=0.7):
        loc = self._loc(loc)
        loc.scroll_into_view_if_needed()
        bb = loc.bounding_box()
        tx, ty = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
        self.pg.mouse.move(tx, ty, steps=max(8, int(dur * 40)))
        self.pause(0.15)
        return bb

    def click(self, loc, after=1.0, dur=0.7):
        bb = self.move(loc, dur)
        vw, vh = self.vp["width"], self.vp["height"]
        self.clicks.append({"t": self._t(), "x": round((bb["x"] + bb["width"] / 2) / vw * 100, 2), "y": round((bb["y"] + bb["height"] / 2) / vh * 100, 2),
                            "w": round(bb["width"] / vw * 100, 2), "h": round(bb["height"] / vh * 100, 2)})
        self.pg.mouse.down()
        self.pause(0.08)
        self.pg.mouse.up()
        self.pg.wait_for_load_state("networkidle")
        self._ocultar()
        self.pause(after)

    def type(self, loc, text, delay=70, after=0.6):
        self.click(loc, after=0.2)
        self._loc(loc).press("Control+A")
        t = self._t()
        self.pg.keyboard.type(text, delay=delay)
        self.typing.append({"t": t, "dur": round(self._t() - t, 2)})
        self.pause(after)

    def _foco(self, bb, tipo):
        vw, vh = self.vp["width"], self.vp["height"]
        self.clicks.append({"t": self._t(), "x": round((bb["x"] + bb["width"] / 2) / vw * 100, 2), "y": round((bb["y"] + bb["height"] / 2) / vh * 100, 2),
                            "w": round(bb["width"] / vw * 100, 2), "h": round(bb["height"] / vh * 100, 2), "tipo": tipo})

    def hover(self, loc, after=0.8):
        bb = self.move(loc)
        self._foco(bb, "foco")      # el zoom también sigue a lo que se señala, sin sonido de clic
        self.pause(after)

    def foco(self, loc):
        """Marca dónde está lo importante ahora (para el zoom) sin mover el ratón, p. ej. una ventana que se abre."""
        self._foco(self._loc(loc).bounding_box(), "foco")

    def drag(self, origen, destino, after=1.0):
        a = self.move(origen)
        self.pg.mouse.down()
        b = self._loc(destino).bounding_box()
        self.pg.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=40)
        self.pg.mouse.up()
        vw, vh = self.vp["width"], self.vp["height"]
        self.clicks.append({"t": self._t(), "x": round((b["x"] + b["width"] / 2) / vw * 100, 2), "y": round((b["y"] + b["height"] / 2) / vh * 100, 2),
                            "w": round(b["width"] / vw * 100, 2), "h": round(b["height"] / vh * 100, 2)})
        self.pause(after)

    def scroll(self, px=400, pasos=8):
        for _ in range(pasos):
            self.pg.mouse.wheel(0, px / pasos)
            self.pause(0.05)
        self.pause(0.6)

    def close(self):
        self.pause(0.8)
        try:
            self.cdp.send("Page.stopScreencast")
        except Exception:
            pass
        t_end = time.time()
        self.ctx.close()
        self.b.close()
        self.p.stop()
        if not self.frames:
            raise SystemExit(f"{self.nom}: no se ha grabado ningún fotograma")
        # vídeo a 30 i/s a partir de las imágenes fechadas (cada imagen dura hasta la siguiente)
        lst = self.fdir / "list.txt"
        with open(lst, "w", encoding="utf-8") as f:
            for i, (fn, t) in enumerate(self.frames):
                nxt = self.frames[i + 1][1] if i + 1 < len(self.frames) else t_end
                f.write(f"file '{Path(fn).as_posix()}'\nduration {max(0.001, nxt - t):.4f}\n")
            f.write(f"file '{Path(self.frames[-1][0]).as_posix()}'\n")
        dst = self.T / "rec" / f"{self.nom}.mp4"
        w, h = self.size["width"], self.size["height"]
        subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-vf", f"fps=30,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(dst)], check=True)
        shutil.rmtree(self.fdir, ignore_errors=True)
        # tiempos medidos desde la primera imagen
        d0 = self.frames[0][1] - self.t0
        fix = lambda t: round(t - d0, 2)
        meta = {"marks": [(l, fix(t)) for l, t in self.marks], "clicks": [dict(c, t=fix(c["t"])) for c in self.clicks],
                "typing": [dict(x, t=fix(x["t"])) for x in self.typing], "errs": self.errs, "mobile": self.mobile,
                "duree": round(t_end - self.frames[0][1], 2), "frames": len(self.frames)}
        (self.T / "rec" / f"{self.nom}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        if self.errs:
            print(f"AVISO {self.nom}: errores durante la grabación (no se maquillan: corrígelos en la aplicación) → {self.errs[:3]}")
        return str(dst), self.errs
