"""Narration timing measurement and 60-90s runtime budget enforcement."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lib.config import ROOT_DIR, get_project_paths, load_settings, load_storyboard, save_storyboard
from lib.logging import get_logger
from lib.media import measure_audio_duration
from lib.validation import validate_runtime_budget

logger = get_logger()


@dataclass
class ShotTiming:
    """Computed timing for a single shot."""

    shot_id: int
    title: str
    start_seconds: float
    end_seconds: float
    narration_duration: float
    visual_padding: float
    shot_duration: float
    narration_path: Path


def compute_timing_plan(
    storyboard: dict[str, Any],
    settings: dict[str, Any],
    *,
    narration_dir: Path | None = None,
    use_targets_if_missing: bool = False,
) -> tuple[list[ShotTiming], dict[str, Any]]:
    """Measure narration WAVs and compute shot & total film durations."""
    n_dir = narration_dir or (ROOT_DIR / "assets" / "narration")
    timing_cfg = settings["timing"]
    default_pad = float(timing_cfg["default_visual_padding_seconds"])
    min_pad = float(timing_cfg["min_visual_padding_seconds"])
    end_card_sec = float(storyboard["config"]["end_card_seconds"])
    min_total = float(storyboard["config"]["min_duration_seconds"])
    max_total = float(storyboard["config"]["max_duration_seconds"])

    measured_list: list[float] = []
    missing_shots: list[int] = []

    for shot in storyboard["shots"]:
        sid = int(shot["id"])
        wav_path = n_dir / f"shot_{sid:02d}.wav"
        if wav_path.exists() and wav_path.stat().st_size > 0:
            dur = measure_audio_duration(wav_path)
            shot["measured_narration_duration"] = round(dur, 3)
            measured_list.append(dur)
        elif use_targets_if_missing:
            dur = max(float(shot["target_duration"]) - default_pad, 2.0)
            measured_list.append(dur)
        else:
            missing_shots.append(sid)

    if missing_shots:
        raise FileNotFoundError(
            f"Missing narration audio files for shots: {missing_shots}. Run narration stage first."
        )

    # First pass with default padding
    paddings = [default_pad for _ in storyboard["shots"]]
    shot_durations = [round(m + p, 3) for m, p in zip(measured_list, paddings)]
    total = round(sum(shot_durations) + end_card_sec, 3)

    # If slightly over max_total, trim visual padding down to min_pad before failing
    if total > max_total:
        excess = total - (max_total - 1.0)
        reducible = sum(max(0.0, p - min_pad) for p in paddings)
        if reducible >= excess and reducible > 0:
            ratio = excess / reducible
            paddings = [round(p - max(0.0, p - min_pad) * ratio, 3) for p in paddings]
            shot_durations = [round(m + p, 3) for m, p in zip(measured_list, paddings)]
            total = round(sum(shot_durations) + end_card_sec, 3)

    # If under min_total (e.g., short lines), distribute gentle visual breathing room
    if total < min_total:
        deficit = (float(timing_cfg["preferred_min_seconds"]) - total)
        extra_per_shot = round(deficit / len(shot_durations), 3)
        paddings = [round(p + extra_per_shot, 3) for p in paddings]
        shot_durations = [round(m + p, 3) for m, p in zip(measured_list, paddings)]
        total = round(sum(shot_durations) + end_card_sec, 3)

    is_valid, validated_total, message = validate_runtime_budget(
        shot_durations,
        end_card_sec,
        min_total=min_total,
        max_total=max_total,
    )

    timings: list[ShotTiming] = []
    cursor = 0.0
    for shot, m_dur, pad, s_dur in zip(storyboard["shots"], measured_list, paddings, shot_durations):
        sid = int(shot["id"])
        shot["final_shot_duration"] = s_dur
        timings.append(
            ShotTiming(
                shot_id=sid,
                title=shot["title"],
                start_seconds=round(cursor, 3),
                end_seconds=round(cursor + s_dur, 3),
                narration_duration=round(m_dur, 3),
                visual_padding=round(pad, 3),
                shot_duration=s_dur,
                narration_path=n_dir / f"shot_{sid:02d}.wav",
            )
        )
        cursor += s_dur

    report = {
        "valid": is_valid,
        "message": message,
        "total_narration_seconds": round(sum(measured_list), 3),
        "total_shots_seconds": round(sum(shot_durations), 3),
        "end_card_seconds": end_card_sec,
        "total_film_seconds": validated_total,
        "bounds": {"min": min_total, "max": max_total},
        "shots": [
            {
                "id": t.shot_id,
                "title": t.title,
                "start": t.start_seconds,
                "end": t.end_seconds,
                "narration_duration": t.narration_duration,
                "visual_padding": t.visual_padding,
                "shot_duration": t.shot_duration,
            }
            for t in timings
        ],
    }
    return timings, report


def run_timing(*, storyboard_path: Path | None = None, write_report: bool = True) -> dict[str, Any]:
    """Compute, persist, and validate the film timing report."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    _, report = compute_timing_plan(storyboard, settings, narration_dir=paths.narration_dir)
    save_storyboard(storyboard, storyboard_path)

    if write_report:
        report_path = paths.reports_dir / "timing-report.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with report_path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    if not report["valid"]:
        raise ValueError(f"Timing budget validation failed: {report['message']}")

    logger.info("Timing budget valid: %s", report["message"])
    return report
