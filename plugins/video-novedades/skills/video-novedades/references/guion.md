# Guiones y voz

## guiones.json
```
python "<skill>/scripts/mejoras.py" esqueleto-guion mejoras.json -o guiones.json --idioma fr --desde "le 30 octobre" [--duracion S]
```
Crea un punto por mejora con `max_caracteres` (su presupuesto), `base` (el « qué cambia ») y `pasos`. Escribe tú cada `texto`:
```json
{"idioma": "fr",
 "intro": "Voici les améliorations apportées à la plateforme depuis le 30 octobre. Chaque point est montré dans la démonstration, avec des données fictives.",
 "outro": "Pour aller plus loin, le guide détaillé reprend chaque point, étape par étape.",
 "puntos": [{"id": "m606", "titulo": "Projet de test", "max_caracteres": 310,
             "texto": "Premier point : les projets de test. Jusqu'ici, ils étaient traités comme de vrais projets. Désormais, on ouvre le projet, on clique sur « Modifier » et on coche « Projet de test ». Le projet reste visible, avec l'étiquette « TEST »."}]}
```
`titulo` (opcional) sustituye al título de la ficha en la tarjeta del vídeo, si hace falta uno más corto.

## Cómo escribir cada texto
- **Antes → Ahora → lo que se ve.** « Jusqu'ici… Désormais… on clique sur… ». Una idea por frase.
- **Natural**, como lo contaría una persona al cliente. No leer la ficha tal cual, ni « Point numéro 7 : ».
- **Contrastado con su grabación**: si la voz dice « on coche », la grabación coche. Mira la grabación antes de escribir.
- **Idioma del cliente**, con su ortografía (en francés, espacio antes de « : ; ? ! » y comillas « »).
- **Presupuesto**: ≤ `max_caracteres` (≈ 15 caracteres/s). Si la voz dura más que la grabación, el final queda en imagen fija; si la grabación es más larga, se acelera hasta ×1,3 (nunca cámara lenta).
- Nombres de botones tal como salen en pantalla, entre « ».
- Sin cifras de dinero de Koralya; sin datos personales.

## Voz con ElevenLabs (opcional)
La clave **no se pide en el chat ni se pega en ningún fichero del repositorio**. Va en `~/.koralya/eleven.env` (o `<video>/.eleven.env`):
```
ELEVENLABS_API_KEY=…
ELEVENLABS_VOICE_ID=…            # tras elegir voz
ELEVENLABS_MODEL_ID=eleven_multilingual_v2   # o eleven_v3
```
1. `voz.py estado <video>` → ¿hay clave?, saldo de caracteres. Sin clave: imprime cómo ponerla; díselo al usuario en una línea y **sigue sin voz**.
2. **Voz NATIVA del idioma**: una voz española leyendo francés suena con acento. `voz.py voces <video> --idioma fr` lista narradores; elige 2-3 y `voz.py muestras <video> --voces a,b,c`. Que el usuario elija escuchando `audio/muestra_*.mp3`. (En un proyecto anterior se eligió « Nicolas — Narrator », `aQROLel5sQbj1vuIVi6B`.)
3. **Presupuesto**: total de `guiones.json` + intro y cierre. `voz.py generar` comprueba el saldo antes y para si se pasa de `limite_caracteres`. Lo ya generado no se vuelve a pedir.
4. Tras generar, vuelve a mirar el saldo (`voz.py estado`): lo que descuenta la cuenta no siempre es la suma de los textos.

## Sin voz
Los puntos van con su título y, como subtítulos, los **pasos de la ficha** (`s`), cada uno en su marca `sN` de la grabación. Funciona bien para enseñar en una reunión con alguien hablando. Cuando llegue la clave: `voz.py generar` → `manifest.py` → `render.py final`. No hay que volver a grabar.
