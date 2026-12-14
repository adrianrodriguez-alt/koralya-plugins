---
name: video-novedades
description: "Genera de forma automática el vídeo de novedades de una plataforma de cliente: recoge la lista de mejoras (Koralya get_changelog, un .md o el guia.json de preparar-reunion), graba cada mejora de verdad en la demo con Playwright (cursor visible, onda en cada clic), y monta con Remotion un vídeo 1080p con intro y logos, tarjetas de zona, zoom suave hacia cada clic, efectos de sonido, subtítulos y voz en off de ElevenLabs (opcional: sin clave, puntos con subtítulos de los pasos y la voz se añade después). Úsala cuando digan « hazme el vídeo de novedades », « vídeo de las mejoras para <cliente> », « graba un vídeo con lo que hemos hecho desde la última reunión », « vídeo de la demo con voz », « vídeo narrado de la guía » o pidan un vídeo explicativo de cambios de una plataforma. No la uses para editar un vídeo que ya existe, para un tutorial de una sola pantalla grabado a mano, ni para la guía en artifact (eso es preparar-reunion)."
---

# Vídeo de novedades

Resultado: `salida/video_<idioma>.mp4` (1920×1080, 30 i/s, H.264 + AAC), su `.srt`, y si hace falta un zip para renderizarlo en otro PC.
Cada mejora se ejecuta de verdad en la demo: el vídeo también es la prueba de que funciona. **No se maquilla nada.**

Habla con el usuario en **castellano**. El vídeo va en el idioma del cliente (normalmente francés).

**Ruta de la skill:** `${CLAUDE_SKILL_DIR}`. En las referencias, `<skill>` es esa ruta. Si ves la variable sin resolver, `<skill>` es la carpeta de este SKILL.md. Los scripts se ejecutan con su ruta completa: `python "<skill>/scripts/manifest.py" <carpeta>`.

**Hazlo todo, pregunta poco.** Solo pregunta lo que no puedes saber (paso 1). Lo demás lo decides tú y lo cuentas al final.

**Siempre en la copia de demostración, y siempre pasando por la skill `copia-demo`.** Es la instancia de pruebas de cada plataforma (datos ficticios, banda DÉMO, « Réinitialiser », correos solo a testers, externos bloqueados) y es donde se graba. Antes de grabar nada (paso 1 bis), compruébala con esa skill; si no existe, se monta sola. Nunca se graba en producción ni con datos reales, aunque lo pidan.

## 1. Arranque (las únicas preguntas)
En UNA sola pregunta, y solo lo que no esté claro ya:
- **Cliente y periodo** (desde qué reunión). Compruébalo tú con `get_periodo` / `get_novedades_instructions`, no de memoria.
- **Plataforma**: la URL de su copia de demostración si la sabes, o la carpeta del código. No preguntes contraseñas: el acceso lo da `copia-demo` (cookie de agente).
- **Duración** (opcional): si no la dan, la decide la cantidad y complejidad de mejoras (`mejoras.py estimar`).
- **Voz**: comprueba tú `voz.py estado`. Si no hay clave de ElevenLabs, díselo en una línea con dónde ponerla (el script imprime cómo) y **sigue sin voz**: no bloquea nada.

## 1 bis. Copia de demostración (obligatorio, automático)
Invoca la skill **`copia-demo:copia-demo`** (herramienta Skill) en modo automático con la URL o la carpeta del proyecto. Ella:
- ejecuta `verificar_demo.py`; si responde « DEMO LISTA », te devuelve la URL, la cookie (`<slug>_demo_session`) y el fichero con su valor (`demo_sesion`);
- si no hay demo o falla algo, **la monta o la arregla sin que nadie lo pida** (en local con el código del proyecto; el servidor, solo con el sí del usuario) y después te devuelve lo mismo.
Si el plugin `copia-demo` no está instalado, dile al usuario `/plugin install copia-demo@koralya` y para: no se graba sin demo.
Comprueba también que los datos de « Prueba » de cada mejora existen en la demo; si faltan, añádelos al `seed_demo` (con `copia-demo`) y rehaz el instantáneo antes de grabar.

## 2. Lista de mejoras → `mejoras.json`
references/fuentes.md. En orden de preferencia:
- Koralya: `get_changelog(cliente[, periodo])` → guarda la respuesta → `mejoras.py desde-changelog`.
- El `guia.json` de la guía de novedades (preparar-reunion) → `mejoras.py desde-guia`.
- Un `.md` (REGISTRO_MEJORAS.md, notas): escribe tú `mejoras.json` con el formato del docstring de `mejoras.py` y valídalo.
Solo lo que el cliente **ve o usa**; nunca importes de dinero de Koralya. Orden = zonas en el orden en que se navega.
Después: `mejoras.py estimar mejoras.json [--duracion S] [--con-voz]` y enséñale al usuario la lista con la duración estimada. Si propone quitar o agrupar, pregúntale.

## 3. Carpeta de trabajo y `video.json`
Fuera de cualquier repositorio (scratchpad o carpeta del cliente con `video/` en `.gitignore`). references/grabacion.md § video.json: cliente (nombre, logo, color), idioma, fecha « desde », URL de la demo y cookie de agente que te dio `copia-demo`, selectores a ocultar (`#koralya-demo-bande`, avisos PWA), puntos de móvil, enlace a la guía.

## 4. Grabar cada punto en la demo
references/grabacion.md. Un guion por punto en `grabacion.json` (o `rec/<id>.py` con `rec_lib.Rec` si hay lógica):
- seguir los pasos de la ficha con los datos de « Prueba », a ritmo humano; marca `s1, s2…` al empezar cada paso;
- `pasar`/`foco` sobre lo que hay que mirar: el zoom lo sigue;
- `python "<skill>/scripts/grabar.py" <carpeta>` y **mira 2-3 fotogramas de cada `rec/<id>.mp4`**.
Si un punto da errores (`rec/<id>.json` → `errs`) o la pantalla está rota: **no lo maquilles**. Avisa al usuario, sácalo del vídeo y sigue.
Antes de grabar, « Réinitialiser » (`verificar_demo.py <url> --cookie … --reiniciar`) para partir del instantáneo. Los puntos que consumen datos se graban una vez y en orden; al acabar, otra vez « Réinitialiser ».

## 5. Guiones y voz
references/guion.md. `mejoras.py esqueleto-guion` crea `guiones.json` con el presupuesto de cada punto; escribe tú cada « texto »: Antes → Ahora → lo que se ve en la grabación, natural, en el idioma del cliente, sin leer la ficha. Contrasta cada guion con su grabación.
- **Con clave:** voz NATIVA del idioma (`voz.py voces` + `voz.py muestras`, el usuario elige) → `voz.py generar`.
- **Sin clave:** deja `guiones.json` escrito igualmente; los puntos salen con los pasos como subtítulos. Cuando llegue la clave: `voz.py generar` + `manifest.py` + render. No se regraba nada.

## 6. Sonido
references/sonido.md. `python "<skill>/scripts/sonidos.py" preparar <carpeta>`: efectos (clic, whoosh, pop, intro, teclas) de la biblioteca del equipo; si faltan, ElevenLabs los genera UNA vez y se guardan; sin clave, sintetizados discretos. Música: solo si hay una buena (`"musica"` en video.json); mejor sin música que con música mala.

## 7. Montaje y render
references/montaje.md.
1. `manifest.py <carpeta>` (línea de tiempo: intro → zona → puntos → cierre; zoom hacia los clics; sonidos; subtítulos; .srt).
2. `render.py fotos <carpeta> --tiempos …`: **mira** la intro, una tarjeta de zona, un zoom y un subtítulo de cada tipo de punto. Corrige antes de renderizar.
3. `render.py avance` (40 s) si hay voz o música, para escuchar niveles.
4. `render.py final` en un PC (≈ 4 min por minuto de vídeo con 12 núcleos). **En un servidor de producción, NO**: `render.py paquete` y que lo renderice la persona en su PC.

## 8. Entrega
En pocas líneas: ruta del vídeo (y del zip si lo hay), duración, puntos incluidos, cuáles con voz, puntos fuera y por qué (fallos de la demo encontrados), y qué tiene que hacer el usuario (verlo, pasarlo al cliente, poner la clave si quiere voz).
Nunca en git: vídeos, audios ni zips. La clave de ElevenLabs no aparece nunca en el chat, el código ni el zip; si se pegó en algún sitio, que la cambie.
