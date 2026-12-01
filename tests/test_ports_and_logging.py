"""Behavior tests for src.ports and src.observability."""

import json
from pathlib import Path
import time

import pytest

from src.observability import (
    DEFAULT_LOG_PATH,
    LatencyMeasurement,
    log_event,
    measure_latency_ms,
)
from src.ports import (
    ManualRetriever,
    ReportDispatcher,
    ServiceBundle,
    VisionAnalyzer,
    YieldPredictor,
    get_default_services,
)
from src.schemas import PrediccionRendimiento


def test_default_services_satisfy_protocols() -> None:
    """get_default_services() returns a ServiceBundle whose members satisfy all Protocols."""
    services = get_default_services()

    assert isinstance(services, ServiceBundle)
    assert isinstance(services.yield_predictor, YieldPredictor)
    assert isinstance(services.vision_analyzer, VisionAnalyzer)
    assert isinstance(services.manual_retriever, ManualRetriever)
    assert isinstance(services.report_dispatcher, ReportDispatcher)


def test_default_services_delegate_to_existing_stubs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default adapters wrap the existing ML, Vision, and RAG stubs with matching outputs."""
    monkeypatch.setattr("src.rag.config.RAG_MODO", "demo")
    services = get_default_services()

    pred = services.yield_predictor.predict(
        {
            "parcela": "P-99",
            "campana": "2026-II",
            "variedad": "Hass",
            "edad_cultivo_anios": 6.0,
            "area_ha": 3.5,
            "temperatura_media_c": 21.0,
            "precipitacion_mm": 80.0,
            "riego": "Goteo",
            "fertilizacion": "NPK",
            "rendimiento_previo_t_ha": 16.5,
        }
    )
    validado = PrediccionRendimiento(**pred)
    assert validado.parcela == "P-99"
    assert validado.rendimiento_estimado_t_ha > 0.0

    vis = services.vision_analyzer.analyze("data_sample/demo_hoja.jpg")
    assert vis["clase"] == "mancha_visible"
    assert vis["es_evaluable"] is True

    rag = services.manual_retriever.retrieve("manchas foliares", top_k=2)
    assert rag["hay_respaldo"] is True
    assert len(rag["fragmentos"]) >= 1

    dispatch_res = services.report_dispatcher.dispatch({"parcela": "P-99"}, enabled=False)
    assert dispatch_res["enviado"] is False
    assert dispatch_res["modo"] == "local_fallback"


def test_service_bundle_allows_swapping_implementations() -> None:
    """ServiceBundle can be constructed with custom/fake implementations for tests or demo."""

    class FakePredictor:
        def predict(self, datos_parcela: dict) -> dict:
            return {"parcela": datos_parcela["parcela"], "rendimiento_estimado_t_ha": 20.0}

    class FakeVision:
        def analyze(self, ruta_imagen: str) -> dict:
            return {"clase": "hoja_sana", "confianza": 0.99, "es_evaluable": True, "advertencia": ""}

    class FakeRetriever:
        def retrieve(self, consulta: str, top_k: int = 4) -> dict:
            return {"hay_respaldo": False, "fragmentos": []}

    class FakeDispatcher:
        def dispatch(
            self, payload: dict, *, webhook_url: str | None = None, enabled: bool = True
        ) -> dict:
            return {"enviado": enabled, "modo": "fake", "detalle": "ok"}

    bundle = ServiceBundle(
        yield_predictor=FakePredictor(),
        vision_analyzer=FakeVision(),
        manual_retriever=FakeRetriever(),
        report_dispatcher=FakeDispatcher(),
    )

    assert bundle.yield_predictor.predict({"parcela": "P-02"})["rendimiento_estimado_t_ha"] == 20.0
    assert bundle.vision_analyzer.analyze("x.png")["clase"] == "hoja_sana"
    assert bundle.manual_retriever.retrieve("riego")["hay_respaldo"] is False
    assert bundle.report_dispatcher.dispatch({}, enabled=True)["modo"] == "fake"


def test_log_event_writes_valid_jsonl_to_tmp_path(tmp_path: Path) -> None:
    """log_event creates parent directories and appends one JSON object per line."""
    log_file = tmp_path / "nested" / "app.log"

    first = log_event("pipeline_started", log_path=log_file, parcela="P-01", modo="demo")
    second = log_event("pipeline_finished", log_path=log_file, parcela="P-01", duracion_ms=12.5)

    assert first["event"] == "pipeline_started"
    assert second["event"] == "pipeline_finished"
    assert log_file.exists()

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2

    parsed_first = json.loads(lines[0])
    parsed_second = json.loads(lines[1])
    assert parsed_first["event"] == "pipeline_started"
    assert parsed_first["parcela"] == "P-01"
    assert "timestamp" in parsed_first
    assert parsed_second["duracion_ms"] == 12.5


def test_log_event_is_idempotent_when_event_id_repeats(tmp_path: Path) -> None:
    """Calling log_event twice with the same event_id writes only one JSONL line."""
    log_file = tmp_path / "app.log"

    r1 = log_event("ficha_dispatched", log_path=log_file, event_id="evt-001", parcela="P-01")
    r2 = log_event("ficha_dispatched", log_path=log_file, event_id="evt-001", parcela="P-01")

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert r1["event_id"] == "evt-001"
    assert r2["event_id"] == "evt-001"


def test_log_event_rejects_empty_event_name(tmp_path: Path) -> None:
    """Boundary validation rejects blank event names."""
    with pytest.raises(ValueError):
        log_event("   ", log_path=tmp_path / "app.log")


def test_measure_latency_ms_measures_independently_without_shared_state() -> None:
    """Nested/separate measure_latency_ms() calls do not interfere with each other."""
    with measure_latency_ms() as outer:
        time.sleep(0.01)
        with measure_latency_ms() as inner:
            time.sleep(0.005)
        assert isinstance(inner, LatencyMeasurement)
        assert inner.elapsed_ms >= 3.0

    assert isinstance(outer, LatencyMeasurement)
    assert outer.elapsed_ms >= inner.elapsed_ms


def test_measure_latency_ms_records_elapsed_on_exception() -> None:
    """Elapsed time is still recorded if the wrapped block raises."""
    with pytest.raises(RuntimeError):
        with measure_latency_ms() as timer:
            time.sleep(0.005)
            raise RuntimeError("boom")

    assert timer.elapsed_ms >= 3.0


def test_default_log_path_points_to_logs_app_log() -> None:
    """DEFAULT_LOG_PATH ends with logs/app.log."""
    assert DEFAULT_LOG_PATH.name == "app.log"
    assert DEFAULT_LOG_PATH.parent.name == "logs"
