# /etc/nginx/sites-available/__SLUG__-demo — copia de demostración de __PROYECTO__
# Instalar: sudo ln -s /etc/nginx/sites-available/__SLUG__-demo /etc/nginx/sites-enabled/ && sudo nginx -t && sudo systemctl reload nginx
# Certificado: sudo certbot --nginx -d __HOST__
server {
    listen 80;
    server_name __HOST__;
    client_max_body_size 50M;

    # que los buscadores no indexen la demo
    add_header X-Robots-Tag "noindex, nofollow" always;

    location /static/ { alias __STATIC_ROOT__/; }
    location /media/  { alias __RUTA__/demo/media/; }

    location / {
        proxy_pass http://127.0.0.1:__PUERTO__;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
