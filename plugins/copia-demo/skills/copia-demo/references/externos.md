# Lo que sale de la plataforma: guardas

Dos capas:
1. **Bloqueo genérico** (`externos.py`): cualquier HTTP por `requests`, `httpx` o `urllib` a un host que no esté en `DEMO_HOSTS_PERMITIDOS` falla con `DemoBloqueado` y se apunta en `demo/logs/externos.log`. Evita fugas, pero el usuario vería un error 500 si el código no lo espera.
2. **Guardas explícitas** en el código del proyecto, para que la demo **se comporte bien**: simula el resultado o muestra un aviso.

## Patrón de guarda
```python
from django.conf import settings

def enviar_sms(numero, texto):
    if getattr(settings, "DEMO", False):
        logger.warning("DÉMO: SMS simulado a %s", numero)
        return {"ok": True, "simulado": True}
    ...  # código de producción, sin tocar
```
- `getattr(settings, "DEMO", False)`: en producción el ajuste no existe y el comportamiento no cambia.
- Devuelve algo con la misma forma que la respuesta real (un id ficticio, un estado « envoyé »), para que la pantalla siga el flujo.
- Si el resultado se enseña (p. ej. « factura enviada a la Administración »), que la interfaz diga « simulé en démo ».

## Qué guardar (lo marca `auditar_externos.py`)
| Categoría | En la demo |
|---|---|
| Correo SMTP / `send_mail` | Ya lo cubre el backend de la demo. Ojo con librerías que abren SMTP por su cuenta (`smtplib` directo): guárdalas. |
| Microsoft Graph / Google APIs (correo, calendario, OneDrive) | Simular. Nunca credenciales del cliente en la demo. |
| SMS, WhatsApp, llamadas | Simular. |
| Pagos (Stripe, Redsys, PayPal, GoCardless) | Simular, o claves *test* del proveedor solo si el pago es lo que se enseña y el usuario lo pide. |
| Redes sociales, publicaciones | Simular; jamás publicar. |
| IA (OpenAI, Anthropic, Mistral…) | Respuesta de ejemplo fija, salvo que la IA sea lo que se enseña: entonces host permitido en `DEMO_HOSTS_PERMITIDOS`, con datos ficticios y avisando del coste. |
| Sitios oficiales (Chorus Pro, URSSAF, impots, AEAT, SII) | Simular siempre. |
| ERP / CRM del cliente (Sage, Odoo, Holded, HubSpot…) | Simular con datos ficticios. |
| Tareas programadas | No corren en la demo (`CRONJOBS = []`, sin beat). |
| Webhooks entrantes | No se registran para la demo. |

**Correos y teléfonos escritos en el código** (avisos a un gestor, copias ocultas): con el backend de la demo no salen, pero muévelos a settings si puedes y que el usuario sepa que existen.

Si un servicio externo es justo lo que hay que enseñar y no se puede simular bien, **pregunta** antes de permitir su host: qué datos salen y a quién.
