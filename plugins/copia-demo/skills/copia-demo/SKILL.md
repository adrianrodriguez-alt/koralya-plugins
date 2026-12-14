---
name: copia-demo
description: "Monta (o comprueba) la copia de demostración de una plataforma Django de cliente: una instancia aparte con su propia base de datos de datos ficticios, banda « DÉMO », botón « Réinitialiser » que vuelve a un instantáneo, correos redirigidos solo a los testers del equipo, llamadas externas bloqueadas (APIs, SMS, pagos, Graph…) y sesión para que los agentes entren sin contraseña. Es donde se prueba todo antes de producción y donde se graban los vídeos. Úsala cuando digan « monta la demo de <plataforma> », « copia de pruebas », « entorno de demostración », « módulo de prueba », « instancia demo », « dónde probamos sin tocar producción », o cuando otra skill (video-novedades, preparar-reunion) necesite una demo y no exista o no responda: en ese caso se activa sola, sin preguntar si hace falta. No la uses para la maqueta inicial de un cliente nuevo a partir del CDC (eso es demo-cliente) ni para desplegar producción."
---

# Copia de demostración

Resultado: la plataforma del cliente funcionando **en paralelo a producción**, con el mismo código y sin ningún dato real:
- base de datos, media, logs y cookies propios (`settings_demo.py` hereda de los de producción);
- datos ficticios y un **instantáneo**; « Réinitialiser » devuelve la demo a ese estado en un segundo;
- banda « DÉMO · données fictives » abajo a la izquierda, con « Réinitialiser » y el selector « ✉ e-mails »;
- correos: no salen (« personne ») o van **solo** al tester elegido, con `[DÉMO → destinatarios originales]` en el asunto;
- llamadas a servicios externos **bloqueadas** y apuntadas en `demo/logs/externos.log`;
- `/__demo__/estado/` (JSON) para que otras skills sepan si la demo existe y está lista.

Habla con el usuario en **castellano**. La banda y los textos de la demo, en francés (idioma de los clientes).

**Ruta de la skill:** `${CLAUDE_SKILL_DIR}` (`<skill>`; si la ves sin resolver, la carpeta de este SKILL.md).

## Reglas que no se saltan
- **Producción no se toca.** Ni su base, ni sus ficheros, ni sus servicios. La demo nunca se crea copiando la base de producción: los datos se inventan (references/datos.md). `reinicio.py` se niega a actuar si la base no está dentro de `demo/`.
- **Nada sale de la demo sin querer**: ni un correo a un cliente real, ni un SMS, ni un pago, ni una publicación. Cada envío externo del código tiene que estar bloqueado o simulado antes de abrir la demo a nadie (references/externos.md).
- **Servidor = confirmación.** Instalar systemd, nginx, certbot o tocar DNS se hace solo con el sí explícito del usuario, mostrándole antes los ficheros. Todo lo demás (código en el repositorio, `demo/` local) lo haces tú.
- Nada de `demo/` en git (el instalador lo añade a `.gitignore`). Ni contraseñas en el chat: el acceso de los agentes es la cookie de `demo_sesion`.

## Cuando te llama otra skill (modo automático)
video-novedades y preparar-reunion llaman aquí antes de grabar o capturar. Entonces:
1. `python "<skill>/scripts/verificar_demo.py" <url> [--cookie nombre=valor]`.
   - **DEMO LISTA** → devuelve la URL, el nombre de la cookie (`<slug>_demo_session`) y cómo obtener su valor (`demo_sesion`), y vuelve a la skill que llamó.
   - **salida 1** (existe pero algo falla) → arregla solo lo que falla (paso 5) y repite.
   - **salida 2** (no hay demo o no responde) → monta la demo (pasos 1-5) en local con el código del proyecto, sin preguntar si hace falta. Pregunta solo lo imprescindible (paso 1).
2. Sin URL: busca en el proyecto `settings_demo.py` / `koralya_demo/`. Si existe, arráncala en local (`runserver --settings=<paquete>.settings_demo`) y verifícala; si no, monta.

## 1. Arranque (las únicas preguntas)
En UNA pregunta y solo lo que no sepas:
- **Proyecto**: la carpeta del código Django (no producción en el servidor: el repositorio local).
- **Dominio de la demo** si va a un servidor (`<slug>-demo.koralya.com`). Para uso local basta `127.0.0.1`.
- **Testers**: correos del equipo que pueden recibir los e-mails de la demo (por defecto, el del usuario).

## 2. Auditoría de lo que sale de la plataforma
`python "<skill>/scripts/auditar_externos.py" <proyecto> --salida <scratchpad>/externos.md`
Lista cada llamada HTTP, correo, SMS, pago, Graph, redes, IA, sitios oficiales, ERP y tarea programada, marcando « SIN GUARDA » las que no tienen `settings.DEMO` cerca, y los correos y teléfonos escritos en el código. **Léela entera**: es la lista de cosas que la demo no puede hacer de verdad.

## 3. Instalar
`python "<skill>/scripts/instalar_demo.py" <proyecto> --host <dominio> --testers a@koralya.es[,b@…]`
Copia la app `koralya_demo/`, crea `settings_demo.py`, añade `/__demo__/` a las urls (solo con DEMO), crea `demo/`, el `.gitignore` y deja en `deploy/demo/` el servicio y el nginx **para revisar**. Revisa `settings_demo.py`: si producción usa otro motor de base, Celery, caché, almacenamiento S3, tareas cron o webhooks, ajústalo (references/arquitectura.md).

## 4. Guardas y datos
- Por cada punto « SIN GUARDA » de la auditoría: guarda con `if settings.DEMO:` (simular, devolver un resultado de ejemplo o mostrar « désactivé en démo ») o déjalo en manos del bloqueo genérico si basta con que falle limpio. Nunca cambies el comportamiento de producción (references/externos.md).
- Base: `python manage.py migrate --settings=<paquete>.settings_demo`, un superusuario de demo y **datos ficticios creíbles** por cada pantalla (references/datos.md); en un comando `seed_demo` del proyecto si no existe.
- `python manage.py demo_instantane --settings=…` cuando los datos estén bien.

## 5. Verificar
references/verificacion.md. `demo_estado` (todo « ok »), `demo_sesion demo --fichero <scratchpad>/sesion.txt`, arrancar y `verificar_demo.py <url> --cookie <slug>_demo_session=<valor>`. Después, en navegador: banda visible, un correo con « personne » y otro al tester, una llamada externa bloqueada, « Réinitialiser » (dos clics) vuelve al instantáneo y la sesión sigue viva. Y la base de producción, igual que antes.

## 6. Servidor (solo con confirmación)
references/despliegue.md: subdominio, servicio systemd con `--settings=…settings_demo`, nginx + certbot, `chown www-data` de `demo/`, migraciones también a la demo y al instantáneo en cada despliegue. Enséñale los ficheros de `deploy/demo/` y pide el sí antes de cada paso en el servidor.

## 7. Entrega
En pocas líneas: URL, cómo entrar (cookie de agente o usuario de demo, sin contraseñas en el chat), qué servicios externos quedan simulados o bloqueados, quién recibe los correos, cómo reiniciar, y lo que falta (por ejemplo, el despliegue si no se confirmó).
