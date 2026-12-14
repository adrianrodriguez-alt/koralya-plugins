# Verificar la demo

## Por dentro
`python manage.py demo_estado --settings=<paquete>.settings_demo`: DEMO activo, base dentro de `demo/`, cookies propias, backend de correo de la demo, bloqueo de externos, instantáneo presente, migraciones al día. Todo « ok » → « DEMO OK ».

## Acceso de los agentes (sin contraseñas)
`python manage.py demo_sesion demo --settings=… --fichero <scratchpad>/sesion.txt`
Escribe el valor de la cookie de sesión de ese usuario. Las otras skills la usan así:
- nombre: `<slug>_demo_session` (lo dice `SESSION_COOKIE_NAME` de `settings_demo.py`);
- valor: el contenido del fichero. No lo pegues en el chat ni en git; pásalo por fichero (video-novedades: `"cookie": {"nombre": "<slug>_demo_session", "fichero": "<ruta>/sesion.txt"}`).
Con sesiones en cookie firmada, la sesión sobrevive a « Réinitialiser ». Caduca con `SESSION_COOKIE_AGE` (2 semanas por defecto): si `verificar_demo.py` no ve la banda, genera otra.

## Por fuera
`python "<skill>/scripts/verificar_demo.py" <url> [--cookie <nombre>=<valor>] [--reiniciar]`
- salida 0 « DEMO LISTA »: `/__demo__/estado/` dice demo + instantáneo, portada 200 y banda visible con sesión;
- salida 1: existe pero falla algo (sin instantáneo, sin banda, error en portada) → corregir;
- salida 2: no hay demo en esa URL o no responde → montar con esta skill.
`--reiniciar` hace un « Réinitialiser » por POST (úsalo al acabar de grabar o de probar).

## En navegador (antes de dar la demo por buena)
1. Banda « DÉMO » visible abajo a la izquierda, sin tapar botones de la interfaz (si tapa algo, ajusta `left/bottom` en `bande.html` para ese proyecto).
2. Una acción que envíe correo con « ✉ personne » → aparece en `demo/correos/`, no sale.
3. Elegir un tester → la misma acción → llega solo al tester con `[DÉMO → …]`.
4. Una acción con servicio externo → simulada (guarda) o bloqueada limpia, apuntada en `externos.log`.
5. Crear/modificar algo → « Réinitialiser » → « Confirmer ? » → los datos vuelven al instantáneo y sigues dentro.
6. La base de producción no ha cambiado (cuenta de filas o última modificación, igual que antes).

## Qué esperan las otras skills
| Skill | Usa |
|---|---|
| video-novedades | URL, cookie de agente, `#koralya-demo-bande` en `ocultar`, `verificar_demo.py --reiniciar` al acabar |
| preparar-reunion (guía de pruebas) | URL de la demo y usuarios de demo para el kit de pruebas, sin contraseñas en la guía |
