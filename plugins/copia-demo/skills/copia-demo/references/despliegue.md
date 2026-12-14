# Despliegue en el servidor (cada paso, con el sí del usuario)

La demo vive en el mismo servidor y la misma carpeta de código que producción, con otro proceso. Antes de cada orden en el servidor: enséñale al usuario qué vas a hacer y espera su confirmación. Si no hay acceso o no lo confirma, deja los ficheros de `deploy/demo/` preparados y dilo en la entrega.

## Pasos
1. **DNS**: registro A/CNAME `<slug>-demo.koralya.com` al servidor (lo hace quien gestiona el dominio).
2. **Código**: desplegar como siempre (la app `koralya_demo/` y `settings_demo.py` van en git).
3. **Carpeta `demo/` y datos**:
   ```
   cd <ruta>
   DJANGO_SETTINGS_MODULE=<paquete>.settings_demo python manage.py migrate
   DJANGO_SETTINGS_MODULE=<paquete>.settings_demo python manage.py seed_demo
   DJANGO_SETTINGS_MODULE=<paquete>.settings_demo python manage.py demo_instantane
   sudo chown -R www-data:www-data demo/
   ```
4. **Servicio**: revisar `deploy/demo/<slug>-demo.service` (ruta, python del entorno, wsgi, puerto libre) →
   `sudo cp deploy/demo/<slug>-demo.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now <slug>-demo`
5. **nginx**: revisar `deploy/demo/nginx.conf` (`STATIC_ROOT`) → copiar a `sites-available`, enlazar, `sudo nginx -t && sudo systemctl reload nginx`.
6. **HTTPS**: `sudo certbot --nginx -d <slug>-demo.koralya.com`.
7. **Verificar** desde fuera: `verificar_demo.py https://<slug>-demo.koralya.com --cookie …` (la cookie, con `demo_sesion` en el servidor).

## En cada despliegue posterior
El flujo de despliegue del proyecto tiene que incluir, además de producción:
```
DJANGO_SETTINGS_MODULE=<paquete>.settings_demo python manage.py migrate
DJANGO_SETTINGS_MODULE=<paquete>.settings_demo python manage.py demo_instantane   # o seed_demo + instantáneo si cambió el modelo
sudo chown -R www-data:www-data demo/
sudo systemctl restart <slug>-demo
```
Si se migra la demo pero no se rehace el instantáneo, « Réinitialiser » vuelve a un esquema viejo. Añádelo al script o la guía de despliegue del proyecto (en el repositorio, no en esta skill).

## Recursos
`Nice=10` y 2 workers: la demo nunca debe quitar CPU a producción. No grabes vídeos ni renderices en el servidor de producción.
