"""Storyboard schema, timing, and final export validation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema

from lib.config import ROOT_DIR


class StoryboardValidationError(Exception):
    """Raised when storyboard.json fails schema or semantic validation."""


@dataclass
class ExportValidationResult:
    """Structured validation result for final exported film files."""

    valid: bool
    path: Path
    duration_seconds: float
    width: int | None
    height: int | None
    fps: float | None
    video_codec: str | None
    audio_codec: str | None
    audio_sample_rate: int | None
    integrated_lufs: float | None = None
    true_peak_dbtp: float | None = None
    subtitles_present: bool = False
    end_card_present: bool = False
    errors: list[str] = field(default_factory=list)


def validate_storyboard(
    storyboard: dict[str, Any],
    schema_path: Path | None = None,
) -> list[str]:
    """Validate storyboard against JSON Schema and semantic rules.

    Raises StoryboardValidationError on any violation.
    Returns a list of non-fatal warnings (if any).
    """
    s_path = schema_path or (ROOT_DIR / "schema" / "storyboard.schema.json")
    with s_path.open("r", encoding="utf-8") as f:
        schema = json.load(f)

    try:
        jsonschema.validate(instance=storyboard, schema=schema)
    except jsonschema.ValidationError as exc:
        raise StoryboardValidationError(f"Schema validation failed: {exc.message}") from exc

    shots = storyboard.get("shots", [])
    seen_ids: set[int] = set()
    expected_ids = list(range(1, 10))
    actual_ids: list[int] = []

    for idx, shot in enumerate(shots):
        sid = shot["id"]
        if sid in seen_ids:
            raise StoryboardValidationError(f"Duplicate shot ID detected: {sid}")
        seen_ids.add(sid)
        actual_ids.append(sid)

        if not shot["narration_am"].strip():
            raise StoryboardValidationError(f"Shot {sid} has empty Amharic narration.")
        if not shot["subtitle_en"].strip():
            raise StoryboardValidationError(f"Shot {sid} has empty English subtitle.")
        if not shot["image_prompt"].strip():
            raise StoryboardValidationError(f"Shot {sid} has empty image_prompt.")
        if not shot["motion_prompt"].strip():
            raise StoryboardValidationError(f"Shot {sid} has empty motion_prompt.")

        measured = shot.get("measured_narration_duration")
        final_dur = shot.get("final_shot_duration")
        if measured is not None and measured <= 0:
            raise StoryboardValidationError(
                f"Shot {sid} has invalid measured_narration_duration: {measured}"
            )
        if final_dur is not None and measured is not None and final_dur < measured:
            raise StoryboardValidationError(
                f"Shot {sid} final_shot_duration ({final_dur}s) is shorter than "
                f"measured narration ({measured}s)."
            )

    if actual_ids != expected_ids:
        raise StoryboardValidationError(
            f"Shots must be ordered 1..9, got {actual_ids}"
        )

    cfg = storyboard.get("config", {})
    min_dur = cfg.get("min_duration_seconds", 60)
    max_dur = cfg.get("max_duration_seconds", 90)
    if min_dur < 60 or max_dur > 90 or min_dur > max_dur:
        raise StoryboardValidationError(
            f"Invalid runtime bounds: min={min_dur}, max={max_dur} (must be within 60..90)."
        )

    warnings: list[str] = []
    variant = cfg.get("shot_9_address_variant")
    if variant is not None and variant not in ("male", "female", "neutral"):
        raise StoryboardValidationError(f"Invalid shot_9_address_variant: {variant}")

    return warnings


def validate_runtime_budget(
    shot_durations: list[float],
    end_card_seconds: float,
    *,
    min_total: float = 60.0,
    max_total: float = 90.0,
) -> tuple[bool, float, str]:
    """Check whether total duration (shots + end card) is within [60, 90] seconds."""
    if len(shot_durations) != 9:
        return False, 0.0, f"Expected 9 shots, got {len(shot_durations)}"
    if end_card_seconds <= 0:
        return False, 0.0, "End card duration must be positive."

    total = round(sum(shot_durations) + end_card_seconds, 3)
    if total < min_total:
        return False, total, f"Total duration {total:.2f}s is below minimum {min_total:.2f}s."
    if total > max_total:
        return False, total, f"Total duration {total:.2f}s exceeds maximum {max_total:.2f}s."
    return True, total, f"Total duration {total:.2f}s is valid ({min_total:.0f}-{max_total:.0f}s)."
