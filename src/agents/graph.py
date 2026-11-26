"""Orquestador agéntico con LangGraph e integración con Webhook de n8n."""

from typing import Any, TypedDict

import requests

from configs.settings import DEMO_MODE, N8N_TIMEOUT_SECONDS, N8N_WEBHOOK_URL
from src.ml.predict import predecir_rendimiento
from src.rag.retriever import consultar_manual_agronomico
from src.schemas import N8nWebhookPayload
from src.vision.predict import analizar_imagen_cultivo


class AgroHassState(TypedDict, total=False):
    """Estado tipado compartido entre los nodos del grafo LangGraph."""

    datos_parcela: dict[str, Any]
    ruta_imagen: str
    consulta_usuario: str
    prediccion: dict[str, Any]
    hallazgo_visual: dict[str, Any]
    rag: dict[str, Any]
    requiere_aprobacion_humana: bool
    aprobado_por_especialista: bool
    recomendacion_de_monitoreo: str
    traza_nodos: list[str]
    errores: list[str]


def generar_ficha_parcela(
    prediccion: dict[str, Any],
    hallazgo_visual: dict[str, Any],
    rag: dict[str, Any],
    recomendacion_de_monitoreo: str,
    enviar_a_n8n: bool = True,
) -> dict[str, Any]:
    """Construye la ficha consolidada y la envía al Webhook de n8n con fallback seguro.

    Args:
        prediccion: Salida de ``predecir_rendimiento``.
        hallazgo_visual: Salida de ``analizar_imagen_cultivo``.
        rag: Salida de ``consultar_manual_agronomico``.
        recomendacion_de_monitoreo: Texto de monitoreo fundamentado en fuentes.
        enviar_a_n8n: Si es True y no está bloqueado, intenta POST al Webhook de n8n.

    Returns:
        Diccionario con el payload generado y el estado del envío a n8n.
    """
    clase_visual = str(hallazgo_visual.get("clase", "no_evaluable"))
    requiere_aprobacion = clase_visual in {"mancha_visible", "dano_mecanico"}
    fuentes = [
        f"{frag['documento']} p.{frag['pagina']}"
        for frag in rag.get("fragmentos", [])
        if "documento" in frag and "pagina" in frag
    ]

    payload = N8nWebhookPayload(
        parcela=str(prediccion.get("parcela", "P-01")),
        rendimiento_estimado_t_ha=float(prediccion.get("rendimiento_estimado_t_ha", 0.0)),
        hallazgo_visual=clase_visual,
        confianza_visual=float(hallazgo_visual.get("confianza", 0.0)),
        requiere_aprobacion_humana=requiere_aprobacion,
        recomendacion_de_monitoreo=recomendacion_de_monitoreo,
        fuentes=fuentes,
    )
    payload_dict = payload.model_dump()

    estado_n8n = {"enviado": False, "modo": "local_fallback", "detalle": "No enviado"}
    if enviar_a_n8n and N8N_WEBHOOK_URL:
        try:
            resp = requests.post(
                N8N_WEBHOOK_URL,
                json=payload_dict,
                timeout=N8N_TIMEOUT_SECONDS,
            )
            estado_n8n = {
                "enviado": resp.ok,
                "modo": "n8n_webhook",
                "status_code": resp.status_code,
                "detalle": "Webhook ejecutado correctamente" if resp.ok else resp.text[:200],
            }
        except requests.RequestException as exc:
            estado_n8n = {
                "enviado": False,
                "modo": "offline_fallback" if DEMO_MODE else "error_fallback",
                "detalle": f"n8n no disponible ({exc}); ficha conservada localmente.",
            }

    return {"ficha": payload_dict, "n8n": estado_n8n}


def ejecutar_flujo_demo(
    datos_parcela: dict[str, Any],
    ruta_imagen: str,
    consulta_usuario: str,
) -> AgroHassState:
    """Ejecución secuencial base mientras se completa el grafo LangGraph completo.

    # TODO [Integrante 1]: Reemplazar este flujo secuencial por el StateGraph de
    # LangGraph con nodos explícitos:
    # validar_entrada -> estimar_rendimiento -> analizar_imagen ->
    # recuperar_documentos -> sintetizar_alerta -> revision_profesional -> registrar_reporte.
    """
    traza: list[str] = ["validar_entrada"]
    pred = predecir_rendimiento(datos_parcela)
    traza.append("estimar_rendimiento")

    vis = analizar_imagen_cultivo(ruta_imagen)
    traza.append("analizar_imagen")

    rag = consultar_manual_agronomico(consulta_usuario)
    traza.append("recuperar_documentos")

    requiere_aprob = vis.get("clase") in {"mancha_visible", "dano_mecanico"}
    recomendacion = (
        "Priorizar inspección presencial en campo y validar con el ingeniero agrónomo."
        if rag.get("hay_respaldo")
        else "Sin respaldo documental suficiente; escalar a revisión agronómica."
    )
    traza.extend(["sintetizar_alerta", "revision_profesional"])

    return {
        "datos_parcela": datos_parcela,
        "ruta_imagen": ruta_imagen,
        "consulta_usuario": consulta_usuario,
        "prediccion": pred,
        "hallazgo_visual": vis,
        "rag": rag,
        "requiere_aprobacion_humana": requiere_aprob,
        "aprobado_por_especialista": False,
        "recomendacion_de_monitoreo": recomendacion,
        "traza_nodos": traza,
        "errores": [],
    }
