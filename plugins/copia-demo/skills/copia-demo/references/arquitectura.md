# Arquitectura de la copia de demostración

Mismo código, otro arranque: `DJANGO_SETTINGS_MODULE=<paquete>.settings_demo`. Producción no carga nada de `koralya_demo` (la app solo está en `INSTALLED_APPS` de la demo y las rutas `/__demo__/` solo existen con `DEMO = True`).

```
<proyecto>/
  koralya_demo/            app reutilizable (copiada por instalar_demo.py, sí va en git)
  <paquete>/settings_demo.py
  demo/                    NO va en git
    db_demo.sqlite3        base de la demo
    media/                 ficheros subidos en la demo
    instantane/            copia para « Réinitialiser » (db + media + fecha.txt)
    logs/                  demo.log, externos.log
    correos/               correos con destino « personne »
    mail_choix.json        destino elegido en la banda
    ultimo_reinicio.json
  deploy/demo/             servicio y nginx para revisar
```

## Piezas de `koralya_demo`
| Fichero | Qué hace |
|---|---|
| `reinicio.py` | `instantane()` y `reinitialiser()`. SQLite con `backup()` y sustitución atómica; Postgres con `pg_dump -Fc`/`pg_restore` (el nombre de la base tiene que contener « demo »). Se niega si `DEMO` es falso o la base no está en `demo/`. |
| `correo.py` | `DemoRedirectionBackend`: « personne » → fichero en `demo/correos/`; tester → reescribe To/Cc/Bcc al tester y pone `[DÉMO → originales]` en el asunto, envía con `DEMO_EMAIL_REAL_BACKEND`. |
| `externos.py` | Al arrancar la demo parchea `requests`, `httpx` y `urllib`: cualquier host fuera de `DEMO_HOSTS_PERMITIDOS` (localhost siempre vale) lanza `DemoBloqueado` y se apunta en `externos.log`. Red de seguridad, **no sustituye** a las guardas del código. |
| `middleware.py` + `bande.html` | Inyecta la banda antes de `</body>` en páginas HTML (no en XHR ni `/__demo__/`). « Réinitialiser » pide un segundo clic (« Confirmer ? »), sin `confirm()` nativo. |
| `views.py` / `urls.py` | `POST /__demo__/reinitialiser/` (usuario autenticado; solo staff con `DEMO_REINICIO_SOLO_STAFF = True`), `POST /__demo__/emails/`, `GET /__demo__/estado/`. |
| comandos | `demo_instantane`, `demo_reinitialiser`, `demo_sesion <usuario> [--fichero]`, `demo_estado`. |

## Ajustes de `settings_demo.py` que dependen del proyecto
- **Postgres en producción**: la demo puede seguir en SQLite si el código no usa funciones propias de Postgres (`ArrayField`, `JSONField` con operadores, búsquedas `__search`, `unaccent`). Si las usa, crea una base `<slug>_demo` con su propio usuario y pon `DATABASES` apuntando a ella; nunca la de producción.
- **Almacenamiento** (S3, Azure): `STORAGES`/`DEFAULT_FILE_STORAGE` al sistema de ficheros local de `demo/media/`.
- **Celery / colas / Redis**: eager y memoria (ya en la plantilla); si hay `beat`, que la demo no lo arranque.
- **Cron** (`django-crontab`, `CRONJOBS`, systemd timers): vacíos en la demo. Si una tarea es parte de lo que se enseña, se lanza a mano con `--settings=…settings_demo`.
- **Webhooks entrantes** (Stripe, Graph, WhatsApp): no se registra la URL de la demo en ningún proveedor.
- **Login externo** (Microsoft, Google, SSO): en la demo, login normal de Django con usuarios ficticios; desactiva el backend externo.
- **Sesiones**: cookie firmada (sobrevive al reinicio). Si el proyecto guarda cosas grandes en sesión (> 4 KB), usa `cache` en vez de base.
- **Seguridad**: `DEBUG` sigue en `False` en el servidor; `SECRET_KEY` puede ser la misma (las cookies tienen otro nombre), pero mejor una propia por entorno si el proyecto ya la lee de variable.

## Plataformas que no son Django
Los principios son los mismos (base propia, datos ficticios, instantáneo, correos al tester, externos bloqueados, banda, `/__demo__/estado/` con `{"demo": true, "instantane": "<fecha>"}`), pero la app no se puede copiar: impleméntalos en el framework del proyecto y verifica con `verificar_demo.py`, que solo necesita esa ruta y la banda `#koralya-demo-bande`.
