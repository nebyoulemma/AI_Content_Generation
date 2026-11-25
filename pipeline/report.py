"""Stage: aggregate runs.jsonl, timing, and export validation into pipeline-summary.json."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from lib.config import ROOT_DIR
from lib.logging import RUNS_LOG_PATH, get_logger

logger = get_logger()


def run_report() -> dict[str, Any]:
    """Generate machine-readable summary report from runs.jsonl and validation reports."""
    runs: list[dict[str, Any]] = []
    if RUNS_LOG_PATH.exists():
        for line in RUNS_LOG_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                runs.append(json.loads(line))

    by_stage = Counter(r.get("stage", "unknown") for r in runs)
    by_status = Counter(r.get("status", "unknown") for r in runs)
    total_latency = round(sum(float(r.get("latency_seconds") or 0.0) for r in runs), 3)

    timing_path = ROOT_DIR / "reports" / "timing-report.json"
    export_path = ROOT_DIR / "reports" / "export-validation.json"

    summary = {
        "total_logged_calls": len(runs),
        "calls_by_stage": dict(by_stage),
        "calls_by_status": dict(by_status),
        "total_measured_latency_seconds": total_latency,
        "timing_report": json.loads(timing_path.read_text(encoding="utf-8")) if timing_path.exists() else None,
        "export_validation": json.loads(export_path.read_text(encoding="utf-8")) if export_path.exists() else None,
    }

    out_path = ROOT_DIR / "reports" / "pipeline-summary.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("Pipeline summary written to %s", out_path)
    return summary
