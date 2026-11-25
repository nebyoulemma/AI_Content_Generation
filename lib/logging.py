"""Structured logging and append-only runs.jsonl telemetry."""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lib.config import ROOT_DIR

RUNS_LOG_PATH = ROOT_DIR / "runs.jsonl"

_SECRET_ENV_VARS = ("GEMINI_API_KEY", "CF_API_TOKEN", "CF_ACCOUNT_ID", "HF_TOKEN")


def redact_secrets(text: str | None) -> str | None:
    """Remove any accidental secret values from log strings."""
    if text is None:
        return None
    cleaned = text
    for var in _SECRET_ENV_VARS:
        val = os.getenv(var, "").strip()
        if val and len(val) >= 6:
            cleaned = cleaned.replace(val, f"[REDACTED:{var}]")
    cleaned = re.sub(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", "Bearer [REDACTED]", cleaned)
    return cleaned


def get_logger(name: str = "heritage") -> logging.Logger:
    """Return a configured console logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        level_name = os.getenv("LOG_LEVEL", "INFO").upper()
        logger.setLevel(getattr(logging, level_name, logging.INFO))
        handler = logging.StreamHandler()
        formatter = logging.Formatter("[%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


def log_run(
    *,
    stage: str,
    shot_id: int | str | None,
    provider: str,
    model: str,
    parameters: dict[str, Any] | None = None,
    seed: int | None = None,
    input_hashes: list[str] | None = None,
    latency_seconds: float = 0.0,
    gpu_minutes: float | None = None,
    estimated_list_price_equivalent: float | None = None,
    status: str = "GENERATED",
    output_path: str | Path | None = None,
    error_type: str | None = None,
    error_message: str | None = None,
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Append a structured JSON record of a model/pipeline call to runs.jsonl."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "shot_id": str(shot_id) if shot_id is not None else "",
        "provider": provider,
        "model": model,
        "parameters": parameters or {},
        "seed": seed,
        "input_hashes": input_hashes or [],
        "latency_seconds": round(float(latency_seconds), 3),
        "gpu_minutes": gpu_minutes,
        "estimated_list_price_equivalent": estimated_list_price_equivalent,
        "status": status,
        "output_path": str(output_path) if output_path else "",
        "error_type": error_type,
        "error_message": redact_secrets(error_message),
    }
    target = log_path or RUNS_LOG_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record
