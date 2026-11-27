"""Observabilidad sin estado mutable compartido: logging JSONL idempotente y medición de latencia."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any

from configs.settings import BASE_DIR

DEFAULT_LOG_PATH = BASE_DIR / "logs" / "app.log"


@dataclass
class LatencyMeasurement:
    """Resultado local de una medición de latencia en milisegundos."""

    elapsed_ms: float = 0.0


@contextmanager
def measure_latency_ms() -> Iterator[LatencyMeasurement]:
    """Mide el tiempo transcurrido en milisegundos sin usar estado global compartido."""
    measurement = LatencyMeasurement()
    start = time.perf_counter()
    try:
        yield measurement
    finally:
        measurement.elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)


def build_log_event(
    event: str,
    *,
    event_id: str | None = None,
    timestamp: str | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Construye un diccionario serializable a JSONL validando el nombre del evento."""
    clean_event = event.strip() if isinstance(event, str) else ""
    if not clean_event:
        raise ValueError("El nombre del evento no puede estar vacío.")

    record: dict[str, Any] = {
        "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
        "event": clean_event,
    }
    if event_id is not None:
        clean_id = event_id.strip()
        if not clean_id:
            raise ValueError("event_id no puede estar vacío si se proporciona.")
        record["event_id"] = clean_id
    record.update(fields)
    return record


def _event_id_exists(path: Path, event_id: str) -> bool:
    """Verifica si ``event_id`` ya fue registrado en el archivo JSONL."""
    if not path.exists():
        return False
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                entry = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict) and entry.get("event_id") == event_id:
                return True
    return False


def log_event(
    event: str,
    *,
    log_path: Path | str = DEFAULT_LOG_PATH,
    event_id: str | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Registra un evento JSONL de forma idempotente y sin handlers globales mutables."""
    record = build_log_event(event, event_id=event_id, **fields)
    target_path = Path(log_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    if event_id is not None and _event_id_exists(target_path, record["event_id"]):
        return record

    serialized = json.dumps(record, ensure_ascii=False, default=str)
    with target_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{serialized}\n")
    return record
