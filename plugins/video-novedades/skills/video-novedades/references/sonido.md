# Efectos de sonido y música

## Efectos
```
python "<skill>/scripts/sonidos.py" preparar <video> [--sin-eleven]
python "<skill>/scripts/sonidos.py" lista
```
| Nombre | Dónde suena | Volumen |
|---|---|---|
| `intro` | al empezar el vídeo | 0,45 |
| `whoosh` | cada tarjeta de zona y el cierre | 0,30 |
| `pop` | cada tarjeta de título de punto | 0,30 |
| `clic` | cada clic de la grabación (no en `pasar`/`foco`) | 0,35 |
| `teclas` | cuando se escribe en un campo | 0,22 |

Discretos a propósito: acompañan, no se notan. Si alguno molesta, `"sfx": false` en `video.json` los quita todos, o borra/cambia su fichero en `<video>/sonidos/` (el proyecto manda).

### De dónde sale cada sonido (para no generarlos cada vez)
1. `<video>/sonidos/<nombre>.mp3|wav`: los del proyecto (sustituyen a los demás).
2. **Biblioteca del equipo**: `$KORALYA_SONIDOS_DIR` o `~/.koralya/sonidos/`. Se rellena sola y se reutiliza en todos los vídeos.
3. **ElevenLabs** (`/v1/sound-generation`), si hay clave: se genera **una vez** y se guarda en la biblioteca. Cuesta créditos solo la primera vez.
4. **Sintetizado** (sin clave): sonidos limpios hechos con numpy, también guardados en la biblioteca.

Para cambiar un sonido del equipo: sustituye el fichero en la biblioteca (`~/.koralya/sonidos/clic.mp3`…). Para regenerarlo con ElevenLabs: bórralo de la biblioteca y vuelve a `preparar`.

### Biblioteca de sonidos en Koralya (propuesta, aún no existe)
Para no tener los sonidos repartidos por los PCs, la biblioteca puede vivir en KoralyaManager. Lo mínimo:
- un modelo `Sonido` (nombre único `clic`, `whoosh`…, fichero mp3, duración, descripción, origen: ElevenLabs/subido, fecha, activo);
- en el conector, `list_sounds()` (nombre, duración, sha256, `download_url` firmado) y `request_sound_upload_link(nombre)` para subir uno nuevo.
Cuando exista, el paso 2 de arriba pasa a ser: Claude llama `list_sounds()`, descarga con `curl` a `~/.koralya/sonidos/` los que falten o cuyo sha256 haya cambiado, y sigue igual. Un sonido generado con ElevenLabs se sube con `request_sound_upload_link` para que el resto del equipo lo tenga. `sonidos.py` no cambia: lee de la biblioteca local.

## Música
`"musica"` en `video.json`:
- `"auto"` (por defecto): `<video>/sonidos/musica.mp3` o `musica.mp3` de la biblioteca si existe; si no, sin música.
- `"eleven"`: genera una pista con ElevenLabs Music (si la cuenta lo permite) y la guarda en la biblioteca.
- `"no"`, o una ruta a un mp3 propio con licencia.
Suave y corporativa, en bucle, más baja cuando habla la voz (ducking automático). **Escúchala en el avance**: si no suena profesional, mejor sin música.

## Niveles
`render.py final` normaliza el audio a −16 LUFS. En el avance, comprueba que la voz se entiende por encima de todo y que ningún efecto da un salto de volumen.
