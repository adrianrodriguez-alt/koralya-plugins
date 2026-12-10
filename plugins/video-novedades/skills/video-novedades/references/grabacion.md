# Grabación en la demo

## Carpeta de trabajo
Fuera de cualquier repositorio (o con la carpeta en `.gitignore`):
```
<video>/
├── video.json          configuración (abajo)
├── mejoras.json        lista (orden del vídeo)
├── grabacion.json      guion de grabación por punto (o rec/<id>.py)
├── guiones.json        textos de la voz
├── rec/                <id>.mp4 + <id>.json (marcas, clics, errores)
├── audio/              voz (si hay clave)
├── sonidos/            efectos (sonidos.py preparar)
├── remotion/           montaje (render.py preparar)
└── salida/             vídeo, .srt, avances, fotos, zip
```

## video.json
```json
{"cliente": {"nombre": "Acme", "logo": "logo-acme.png", "color": "#0f766e"},
 "empresa_logos": ["logos/koralya.png"],
 "idioma": "fr", "desde": "30 octobre 2026",
 "base_url": "https://demo.cliente.koralya.com",
 "cookie": {"nombre": "sessionid", "fichero": "rec/session.txt"},
 "login": {"url": "/accounts/login/", "usuario": "demo@…", "clave": "…", "clics": ["label[for=p-ana]"]},
 "ocultar": ["#demo-bande", ".pwa-install-hint"],
 "movil": ["m623"],
 "guia_url": "https://claude.ai/artifact/…",
 "fuente": "Open Sans", "zoom": true, "sfx": true, "musica": "auto",
 "duracion_objetivo": null, "limite_caracteres": 8000}
```
- **Acceso**: `cookie` (sesión creada por script en la demo, sin contraseña: ver abajo) **o** `login` (formulario; `clics` para elegir un perfil o aceptar cookies). Nunca producción con datos reales.
- `fuente`: la de la plataforma del cliente si es de Google Fonts (mírala en su CSS); si no, « Open Sans ».
- `empresa_logos`: solo logos oficiales. Comprueba que el dominio es el de la empresa correcta (herahub.com resultó ser otra empresa).
- `textos` (opcional) sustituye los textos de la intro/cierre: `intro_titulo`, `intro_desde`, `realizado`, `kicker`, `lateral`, `movil`, `outro_kicker`, `outro_titulo`.

Sesión de demo sin contraseña (Django), para `cookie`:
```python
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.auth import get_user_model
u = get_user_model().objects.get(username="demo"); s = SessionStore()
s["_auth_user_id"] = str(u.pk); s["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
s["_auth_user_hash"] = u.get_session_auth_hash(); s.create(); print(s.session_key)   # → rec/session.txt
```

## grabacion.json (sin escribir Python)
```json
{"puntos": [{"id": "m606", "movil": false, "pasos": [
  {"ir": "/projets/", "espera": 1.5}, {"marca": "s1"},
  {"clic": "a:has-text('Maison à marquer')", "despues": 1.8}, {"marca": "s2"},
  {"clic": "a[href*='/modifier/']"}, {"pasar": "input[name=est_test]"},
  {"clic": "input[name=est_test]"}, {"marca": "s3"},
  {"clic": "button[type=submit]:has-text('Enregistrer')", "despues": 2}]}]}
```
Pasos: `ir`, `clic`, `escribir` [sel, texto], `elegir` [sel, valor], `pasar` (hover), `foco` (lo importante está aquí, sin mover el ratón), `arrastrar` [origen, destino], `scroll` px, `tecla`, `esperar` sel, `pausa` s, `marca`.
```
python "<skill>/scripts/grabar.py" <video> [--solo m606,m650]
```
Con lógica (esperar a la IA, leer un id generado, ventanas que dependen de datos), escribe `rec/<id>.py`:
```python
import sys; sys.path.insert(0, r"<skill>/scripts")
from rec_lib import Rec
r = Rec("m615", trabajo=r"<video>"); pg = r.pg
r.goto("/projets/1/?tab=planning", 2.5); r.mark("s1")
r.click(pg.locator("[data-tache]").first, after=1.8); r.mark("s2")
r.type("#inc-jours", "5", delay=150); r.foco("#inc-preview"); r.pause(3)
print(r.close())
```

## Reglas
- **Una marca `sN` al empezar cada paso** de la ficha: sin voz, los subtítulos de cada paso aparecen en su marca.
- **Ritmo humano**: deja leer (1,5-2,5 s tras cada pantalla nueva), nada de saltos. 8-25 s por punto.
- **Zoom**: sigue a los clics, `pasar` y `foco`. Señala con `pasar`/`foco` lo que hay que mirar tras un clic (una ventana que se abre en otro sitio, un total que cambia), si no el zoom se queda en el botón.
- **Locale del cliente** (`fr-FR` por defecto): si una fecha sale en formato de EE. UU., repite la toma.
- **Ocultar** la banda de demo y avisos flotantes (`ocultar`).
- **Errores**: `rec/<id>.json` → `errs` (JS, ventanas nativas, HTTP ≥ 400). **No se maquillan**: se anota, el punto sale del vídeo y se avisa al usuario para corregirlo en la aplicación.
- **Puntos que consumen datos** (enviar, validar, rescindir): una sola toma, en orden; al acabar, restaurar la demo («Réinitialiser»).
- En un servidor que sirve producción: `nice -n 10 python grabar.py …`.

## Revisión (obligatoria)
Para cada punto, saca 2-3 fotogramas y míralos con Read:
```
ffmpeg -loglevel error -ss 3 -i rec/<id>.mp4 -frames:v 1 rec/<id>_3s.png
```
Busca: pantallas de error, cosas tapadas, datos que no son de demo, el cursor fuera de lo que se explica.
