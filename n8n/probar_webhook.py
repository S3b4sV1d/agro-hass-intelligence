"""Prueba manual del Webhook de n8n con un payload válido de ``N8nWebhookPayload``.

Uso (desde la raíz del repositorio, con Tailscale conectado):
    python n8n/probar_webhook.py --test --escenario alerta    # URL de prueba (workflow en "Execute workflow")
    python n8n/probar_webhook.py --escenario normal           # URL de producción (workflow ACTIVO)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from configs import settings  # noqa: E402
from src.schemas import N8nWebhookPayload  # noqa: E402

ESCENARIOS = {
    "normal": N8nWebhookPayload(
        parcela="P-01",
        rendimiento_estimado_t_ha=14.2,
        hallazgo_visual="hoja_sana",
        confianza_visual=0.91,
        requiere_aprobacion_humana=False,
        recomendacion_de_monitoreo="Monitoreo de rutina según protocolo de inspección.",
        fuentes=["inia_pe_cosecha_hass_2011.pdf p.5"],
    ),
    "alerta": N8nWebhookPayload(
        parcela="P-07",
        rendimiento_estimado_t_ha=12.6,
        hallazgo_visual="mancha_visible",
        confianza_visual=0.78,
        requiere_aprobacion_humana=True,
        recomendacion_de_monitoreo="Inspección adicional del lote; validar con el ingeniero agrónomo.",
        fuentes=["agrosavia_enfermedades_cauca_2023.pdf p.12"],
    ),
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--escenario", choices=ESCENARIOS, default="normal")
    ap.add_argument("--test", action="store_true", help="usar /webhook-test/ en lugar de /webhook/")
    ap.add_argument("--url", default=settings.N8N_WEBHOOK_URL)
    args = ap.parse_args()

    url = args.url.replace("/webhook/", "/webhook-test/") if args.test else args.url
    payload = ESCENARIOS[args.escenario].model_dump()
    print(f"POST {url}\n{json.dumps(payload, ensure_ascii=False, indent=2)}")
    try:
        resp = requests.post(url, json=payload, timeout=settings.N8N_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        print(f"\nNO SE PUDO CONECTAR: {exc}\n¿Tailscale conectado? ¿Servidor encendido?")
        return 2
    print(f"\nHTTP {resp.status_code}\n{resp.text[:500]}")
    if resp.status_code == 404:
        print("404: workflow inactivo (producción) o no está escuchando (prueba). Ver docs/ml/GUIA_N8N.md")
    return 0 if resp.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
