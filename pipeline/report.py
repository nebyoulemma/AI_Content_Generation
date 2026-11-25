"""Stage: aggregate runs.jsonl, timing, and export validation into pipeline-summary.json."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from lib.config import ROOT_DIR, get_project_paths, load_storyboard
from lib.logging import RUNS_LOG_PATH, get_logger

logger = get_logger()


def run_report(storyboard_path: Path | None = None) -> dict[str, Any]:
    """Generate machine-readable summary report from runs.jsonl and validation reports."""
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    runs: list[dict[str, Any]] = []
    if RUNS_LOG_PATH.exists():
        for line in RUNS_LOG_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                runs.append(json.loads(line))

    by_stage = Counter(r.get("stage", "unknown") for r in runs)
    by_status = Counter(r.get("status", "unknown") for r in runs)
    total_latency = round(sum(float(r.get("latency_seconds") or 0.0) for r in runs), 3)

    timing_path = paths.reports_dir / "timing-report.json"
    export_path = paths.reports_dir / "export-validation.json"

    summary = {
        "project_slug": paths.slug,
        "total_logged_calls": len(runs),
        "calls_by_stage": dict(by_stage),
        "calls_by_status": dict(by_status),
        "total_measured_latency_seconds": total_latency,
        "timing_report": json.loads(timing_path.read_text(encoding="utf-8")) if timing_path.exists() else None,
        "export_validation": json.loads(export_path.read_text(encoding="utf-8")) if export_path.exists() else None,
    }

    out_path = paths.reports_dir / "pipeline-summary.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("Pipeline summary written to %s", out_path)
    return summary
