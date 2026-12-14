# Datos de la demo

**Siempre inventados.** La demo no se crea copiando la base de producción, ni « anonimizándola »: un volcado anonimizado sigue llevando estructura, importes, fechas y textos libres del cliente, y la demo la ven terceros y sale en vídeos. Si alguien lo pide, explica por qué no y ofrece datos ficticios con la misma forma.

## Cómo
- Un comando del proyecto `python manage.py seed_demo --settings=…settings_demo` (créalo si no existe) que se pueda repetir: borra lo de la demo y lo vuelve a crear. Así el instantáneo se rehace en segundos tras una migración.
- **Cada pantalla con contenido**: listados con 8-20 filas, fichas completas, estados variados (pendiente, validado, rechazado, archivado), al menos un caso con avisos o errores de validación y un caso vacío si la pantalla lo contempla.
- **Creíbles y del país del cliente**: nombres de empresa y personas franceses inventados, direcciones de calles genéricas, importes redondos razonables, fechas alrededor de hoy (pasadas y futuras) para que calendarios y plazos tengan sentido.
- **Marcados**: añade « (démo) » o un sufijo similar en los nombres principales, para que una captura nunca se confunda con datos reales.
- **Contactos imposibles**: correos `@exemple.test`/`@demo.invalid`, teléfonos `+33 6 00 00 00 xx`, IBAN de ejemplo de la documentación del banco (nunca uno real). Así, aunque se escape un envío, no llega a nadie.
- **Usuarios**: un superusuario `demo` y un usuario por rol que se enseñe (administrador, gestor, cliente…). Las contraseñas no se escriben en el chat ni en la guía: para los agentes está la cookie de `demo_sesion`; para personas, se dan por el canal habitual.
- **Ficheros**: PDF/imágenes de ejemplo generados (nunca documentos del cliente) en `demo/media/`.
- Lo que los vídeos y las guías van a usar (« Prueba » de cada mejora en preparar-reunion / video-novedades) tiene que existir en la demo: repásalo al crear los datos.

## Instantáneo
Cuando los datos estén bien: `demo_instantane`. Cada « Réinitialiser » vuelve exactamente ahí (base y media). Rehazlo después de cada `migrate` de la demo o cambio en `seed_demo`: un instantáneo con un esquema viejo rompe la demo al reiniciar (`demo_estado` lo avisa si faltan migraciones).
