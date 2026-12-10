# Montaje y render

## Línea de tiempo
```
python "<skill>/scripts/manifest.py" <video> [--hasta N] [--sin-zoom] [--sin-sfx]
```
`intro` (logo del cliente, « Améliorations et corrections de la plateforme — depuis le … », « Réalisé par » + logos) → `zona` (al cambiar de zona) → `punto` × N → `cierre` (enlace a la guía si hay `guia_url`).

Cada punto:
- tarjeta de título grande (~2,5 s) que se reduce a una etiqueta « 07 · ZONE / Título » arriba a la izquierda;
- la grabación reducida (~87 %) sobre un fondo del color del cliente, con una **franja propia para los subtítulos** debajo (nunca tapan la interfaz);
- **zoom suave** (×1,45, o ×1,25 en bloques grandes) hacia cada clic, `pasar` o `foco`; los seguidos (< 2,8 s) comparten zoom y se desplaza de uno a otro; se aleja 1,4 s después; nunca durante la tarjeta de título;
- voz (si hay) o los pasos como subtítulos;
- si la voz dura más que la grabación: **imagen fija del último fotograma** (no `<Freeze>`, que puede dejar la pantalla en blanco);
- móvil: la grabación dentro de un marco de teléfono, con « Sur téléphone ».

El tema sale del color del cliente: fondo oscuro teñido de su color, acento = su color, fuente de `video.json`.

## Revisar antes de renderizar
```
python "<skill>/scripts/render.py" fotos <video> --tiempos 3,10,27.5,44
```
Los tiempos: mira el resumen que imprime `manifest.py` (o `remotion/src/manifest.json`). Mira con Read, como mínimo:
- la intro (logo nítido, fuente correcta: si sale con serifa, la fuente no ha cargado);
- una tarjeta de zona;
- un punto en pleno zoom (que lo importante quede dentro);
- un subtítulo de voz y uno de pasos (2 líneas máximo, sin cortar palabras).

Si hay voz o música: `render.py avance <video> --segundos 40` y **escúchalo** (niveles, ducking).

## Render
```
python "<skill>/scripts/render.py" final <video>       # salida/video_<idioma>.mp4, audio a −16 LUFS
```
- 1920×1080, 30 i/s, H.264 `--crf 17`. Con menos calidad la letra pequeña de la interfaz se ve borrosa.
- Tiempo: en un PC de 12 núcleos, unos 4 min por minuto de vídeo (75 s → 5 min). En un servidor de 2 núcleos, **horas**: allí solo `fotos`/`avance` y
  ```
  python "<skill>/scripts/render.py" paquete <video>   # salida/video_render_<idioma>.zip, sin node_modules ni claves
  ```
  que la persona renderiza en su PC con el LEEME que va dentro (`npm install` + `npx remotion render …`). Pruébalo descomprimiéndolo aparte.
- Remotion es gratuito para empresas de hasta 3 personas; si no, hace falta su licencia de empresa (remotion.pro). Coméntalo si no está claro.

## Comprobaciones del vídeo final
```
ffprobe -v error -show_entries stream=codec_name,width,height -show_entries format=duration -of compact=p=0 salida/video_fr.mp4
```
- 1920×1080, h264 + aac, duración ≈ la del manifest.
- Saca 3-4 fotogramas del vídeo final (`ffmpeg -ss <t> -i salida/video_fr.mp4 -frames:v 1 x.png`) y míralos.
- Nada de datos reales; logos correctos; mismo orden que la guía.
