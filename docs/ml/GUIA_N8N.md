# Guía n8n — Workflow `ficha-parcela` (Integrante 2)

Flujo: **Webhook (POST) → Normalizar payload → Google Sheets (historial) → ¿hay daño o intervención? → Telegram → Responder OK**

Archivo: `n8n/workflows/ficha_parcela.json` (n8n 1.x). Prueba rápida: `python n8n/probar_webhook.py`.

> **Privacidad:** esta instancia es de un compañero y él tiene acceso de administrador. Usa **solo** un bot de Telegram y una cuenta de servicio de Google creados para este proyecto, y una hoja que no contenga nada personal.

## 1. Importar el workflow
1. En n8n, entra a **Workflows** y crea uno nuevo (botón **Construir un flujo de trabajo**).
2. Menú **⋯** (arriba a la derecha) → **Import from file…** → elige `n8n/workflows/ficha_parcela.json`.
3. Verás 6 nodos. Los de Google Sheets y Telegram aparecerán con aviso rojo hasta configurar credenciales (pasos 2 y 3).

## 2. Google Sheets (historial)
1. En <https://console.cloud.google.com> crea un proyecto → **APIs y servicios → Biblioteca → Google Sheets API → Habilitar**.
2. **Credenciales → Crear credenciales → Cuenta de servicio**. Entra a la cuenta → pestaña **Claves → Agregar clave → JSON** (se descarga un archivo; no lo subas a Git).
3. Crea una hoja de cálculo de Google con una pestaña llamada **`historial`** y esta fila 1 (exacta):
   `fecha_registro | parcela | rendimiento_estimado_t_ha | hallazgo_visual | confianza_visual | requiere_aprobacion_humana | recomendacion_de_monitoreo | fuentes | nivel_alerta`
4. **Compártela** con el correo de la cuenta de servicio (`...@...iam.gserviceaccount.com`) como **Editor**.
5. En n8n: nodo **Guardar historial** → **Credential → Create new → Google Service Account API**: pega el `client_email` y el `private_key` del JSON.
6. En el mismo nodo, en **Document**, pega el ID de la hoja (lo que va entre `/d/` y `/edit` en su URL).

## 3. Telegram (alerta)
1. En Telegram abre **@BotFather** → `/newbot` → guarda el **token**.
2. Escribe cualquier mensaje a tu bot. Abre en el navegador `https://api.telegram.org/bot<TOKEN>/getUpdates` y copia el número `chat → id`.
3. En n8n: nodo **Alerta por Telegram** → **Credential → Create new → Telegram API**: pega el token. En **Chat ID** pon el número del paso anterior.

## 4. Probar
1. En el lienzo pulsa **Execute workflow** (el webhook queda escuchando la URL de **prueba**).
2. Con Tailscale conectado, desde la raíz del repo:
   ```bash
   python n8n/probar_webhook.py --test --escenario alerta
   ```
3. Debe aparecer: fila nueva en la hoja, mensaje en Telegram y `HTTP 200` con `{"ok": true, ...}`.
4. Prueba también `--escenario normal` (guarda en la hoja pero **no** envía Telegram).
5. Activa el workflow con el interruptor **Active** (arriba a la derecha) y prueba la URL de **producción** (sin `--test`): es la que usa la app (`N8N_WEBHOOK_URL`).

## 5. Exportar el flujo para Git
Menú **⋯ → Download** y reemplaza `n8n/workflows/ficha_parcela.json`. El JSON guarda solo el nombre de las credenciales, no los secretos. Antes de hacer commit, busca que no aparezcan tokens (`grep -i token n8n/workflows/ficha_parcela.json`).

## 6. Problemas frecuentes
| Síntoma | Causa y solución |
|---|---|
| `404` con un **GET** en el navegador | Normal: el webhook solo acepta **POST**. |
| `404` con POST | Producción: el workflow no está **Active**. Prueba: no pulsaste **Execute workflow** o usas `/webhook/` en vez de `/webhook-test/`. |
| No conecta | Tailscale apagado o el servidor del compañero apagado. |
| `500` | Abre **Executions** en n8n y mira el nodo en rojo (credencial, ID de hoja o `chat id`). El nodo *Normalizar payload* falla si faltan campos del contrato. |
| Sheets "permission denied" | La hoja no está compartida con el correo de la cuenta de servicio. |

## 7. Contrato con el Integrante 1
- URL: `N8N_WEBHOOK_URL` (`.../webhook/ficha-parcela`), método **POST**, cuerpo JSON `N8nWebhookPayload`.
- Respuesta correcta: `200` + `{"ok": true, "parcela": ..., "nivel_alerta": "NORMAL|REVISAR", "registrado": true}`.
- Hay alerta si `hallazgo_visual` es `mancha_visible` o `dano_mecanico`, o si `requiere_aprobacion_humana` es `true`.
- No hay cabecera de autenticación: la red privada de Tailscale es la barrera. Si el equipo la quiere, se agrega *Header Auth* en el nodo Webhook y el `requests.post` envía la cabecera.
- Si n8n no responde, el agente debe conservar la ficha localmente (ya lo hace `generar_ficha_parcela`).
- El día de la feria la laptop con Streamlit debe estar en la Tailnet; si no, la demo sigue sin alerta externa.
