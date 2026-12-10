# Fuentes de la lista de mejoras

El vídeo sigue **una lista** (`mejoras.json`) en **un orden**: por zonas, en el orden en que se navega la aplicación. Si hay guía de novedades o lista en Koralya, el vídeo va en su mismo orden y con sus mismos números: quien ve el punto 7 en el vídeo encuentra la ficha 7 en la guía.

## 1. Koralya (la fuente normal)
Conector KoralyaManager (cárgalo con ToolSearch; empieza por `who_am_i`):
- `get_novedades_instructions(cliente)`: fecha de corte sugerida (suivi anterior o última reunión), portada (nombre de la plataforma, color, idioma), zonas y orígenes.
- `get_changelog(cliente)`: la lista del periodo en curso; `get_changelog(cliente, periodo=<id>)` para uno pasado (los ids salen de `get_periodo`). Cada cambio trae zona, origen, código, fecha, textos ES/FR (`n` título, `h` frase, `q` qué cambia, `s` pasos), URL y capturas.
- Si la lista es larga, algunos cambios llegan sin textos (`textos: false`): léelos con `get_changelog(cliente, cambio=<id>)` y completa el JSON.

Guarda la respuesta tal cual en `changelog.json` y convierte:
```
python "<skill>/scripts/mejoras.py" desde-changelog changelog.json -o mejoras.json --idioma fr
```
Si el periodo en curso está vacío (acaba de abrirse), mira el anterior: el vídeo suele ser de lo hecho **hasta** el último suivi.

La portada de Koralya da el color del cliente y el nombre de la plataforma: úsalos en `video.json`. El logo del cliente se sube en su ficha de Koralya; si no está, búscalo en `static/` del proyecto o en su web.

## 2. La guía de novedades (preparar-reunion)
```
python "<skill>/scripts/mejoras.py" desde-guia <ruta>/guia.json -o mejoras.json
```
Mismo formato; el vídeo hereda su orden, títulos y pasos.

## 3. Un .md
`REGISTRO_MEJORAS.md` (entradas `M-NNN`), notas de reunión `contexto/reuniones/*_mejoras.md`, o lo que diga el usuario. Léelo y escribe `mejoras.json` tú (formato en el docstring de `mejoras.py`):
- una entrada por mejora **visible** para el usuario (fuera refactors, tests, servidores);
- `q` con « Antes: … / Ahora: … » sacado del texto, nunca inventado;
- `s` = pasos de una línea con el camino desde el menú, en el idioma del vídeo (y en el otro si existe);
- `url` = pantalla de partida **en la demo**.
Después `mejoras.py validar mejoras.json --idioma fr`.

## Reglas de contenido
- Nunca importes de dinero de Koralya (facturación, horas). Los precios que maneja la aplicación del cliente sí pueden salir: son sus datos de demo.
- Nada de datos personales reales: todo se graba en la copia de demostración con datos ficticios.
- Agrupa por zona; dentro de cada zona, lo más visible primero.

## Duración
`mejoras.py estimar mejoras.json [--duracion S] [--con-voz]` calcula ~3 s + 4 s por paso de grabación (o la voz: ~15 caracteres/s), más intro, tarjetas de zona y cierre. Un punto nunca baja de ~9 s.
- Sin duración pedida: la que salga. 10-15 mejoras ≈ 3-5 min; 50 ≈ 15-20 min.
- Con duración pedida: reparte los caracteres de voz; si no cabe, propone qué quitar o agrupar (lo de menor prioridad). **Pregunta antes de quitar nada.**
