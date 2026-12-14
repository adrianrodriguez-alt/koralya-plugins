# copia-demo

Skill de Claude Code que monta la **copia de demostración** de una plataforma Django de cliente. Es una instancia aparte, con el mismo código que producción y sin ningún dato real. Ahí se prueba todo antes de producción y se graban los vídeos de novedades.

Qué incluye la demo:
- base de datos, ficheros, logs y cookies propios, con datos ficticios;
- banda « DÉMO · données fictives » con el botón « Réinitialiser », que vuelve a un instantáneo en un segundo;
- correos que no salen o que van **solo** al tester elegido (selector « ✉ e-mails » en la banda);
- llamadas a servicios externos (APIs, SMS, pagos, Graph…) bloqueadas o simuladas, y apuntadas en un log;
- una sesión para que los agentes entren sin contraseña;
- `/__demo__/estado/` para que otras skills sepan si la demo está lista.

**video-novedades** la usa siempre antes de grabar: si la plataforma no tiene demo, esta skill se activa sola y la monta.

## Instalar
```
/plugin marketplace add adrianrodriguez-alt/koralya-plugins
/plugin install copia-demo@koralya
```
Pídelo con tus palabras, por ejemplo « monta la copia de demostración de <plataforma> », o llámala con `/copia-demo:copia-demo`.

## Qué hace sola y qué no
- En el **repositorio** lo hace todo sola: audita las llamadas externas, instala la app `koralya_demo`, crea `settings_demo.py`, añade las guardas, crea los datos ficticios y el instantáneo, y verifica en el navegador.
- En el **servidor** (systemd, nginx, certbot) no toca nada sin tu sí. Deja los ficheros en `deploy/demo/` para que los revises.
- Nunca copia la base de producción y nunca la modifica.

## Requisitos
Python 3.10+ y Django 3.2+. Para verificar: `pip install requests playwright`, y Google Chrome (o `python -m playwright install chromium`).
