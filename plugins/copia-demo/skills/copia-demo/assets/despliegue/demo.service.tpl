# /etc/systemd/system/__SLUG__-demo.service — copia de demostración de __PROYECTO__
# Instalar: sudo cp … /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now __SLUG__-demo
[Unit]
Description=__PROYECTO__ — copia de demostración (datos ficticios)
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=__RUTA__
Environment=DJANGO_SETTINGS_MODULE=__SETTINGS_DEMO__
ExecStart=__PYTHON__ -m gunicorn __WSGI__ --bind 127.0.0.1:__PUERTO__ --workers 2 --timeout 120
Nice=10
Restart=on-failure

[Install]
WantedBy=multi-user.target
