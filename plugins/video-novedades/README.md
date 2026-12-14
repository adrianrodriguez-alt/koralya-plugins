# video-novedades

Skill de Claude Code que hace sola el **vídeo de novedades** de la plataforma de un cliente:

1. Recoge la lista de mejoras desde Koralya (`get_changelog`), un `.md` o la guía de `preparar-reunion`.
2. Graba cada mejora de verdad en la demo con Playwright, con el cursor visible y una onda en cada clic.
3. Monta con Remotion un vídeo 1920×1080 con:
   - intro con logos;
   - tarjetas de zona;
   - zoom suave hacia cada clic;
   - efectos de sonido;
   - subtítulos;
   - voz en off (ElevenLabs, opcional).

La duración sale de cuántas mejoras haya y de lo complejas que sean. Si le pides una duración, reparte el texto o te propone qué agrupar.

## Instalar
```
/plugin marketplace add adrianrodriguez-alt/koralya-plugins
/plugin install video-novedades@koralya
```
Abre una conversación nueva y pídelo con tus palabras, por ejemplo « hazme el vídeo de novedades de <cliente> desde la última reunión ». También puedes llamarla directamente con `/video-novedades:video-novedades`.

## Requisitos
- Python 3.11+ con `pip install playwright requests numpy imageio-ffmpeg`, Google Chrome (o `python -m playwright install chromium`) y `python -m playwright install ffmpeg`.
- **Node.js 18+** para el montaje (Remotion se instala solo la primera vez).
- El plugin **copia-demo** (`/plugin install copia-demo@koralya`). El vídeo se graba siempre en la copia de demostración de la plataforma, con datos ficticios. Si la plataforma todavía no tiene demo, la skill la monta antes de grabar. Nunca se graba en producción.
- **ElevenLabs** (opcional): la clave va en `~/.koralya/eleven.env`, con la línea `ELEVENLABS_API_KEY=…`. Sin clave, el vídeo sale con los pasos como subtítulos, y la voz se añade después sin volver a grabar.
- **Remotion** es gratuito para empresas de hasta 3 personas. Si no es el caso, hace falta su licencia de empresa.

## Sonidos
Los efectos de sonido (clic, whoosh, pop, intro y teclas) se guardan en `~/.koralya/sonidos/` y se reutilizan siempre. Si falta alguno, ElevenLabs lo genera una sola vez; sin clave, se usa uno sintetizado. Ver `skills/video-novedades/references/sonido.md`, que incluye la propuesta de biblioteca de sonidos en Koralya.
