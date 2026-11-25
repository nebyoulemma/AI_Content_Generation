"""Tests for narration timing and 60-90s runtime budget validation."""

from __future__ import annotations

import wave
from pathlib import Path

import pytest

from lib.config import load_settings, load_storyboard
from lib.validation import validate_runtime_budget
from pipeline.timing import compute_timing_plan


def _make_silent_wav(path: Path, duration_sec: float, rate: int = 24000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(duration_sec * rate)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * frames)


def test_runtime_budget_bounds() -> None:
    ok, total, _ = validate_runtime_budget([8.5] * 9, 3.0)
    assert ok is True
    assert total == 79.5

    too_short, _, _ = validate_runtime_budget([5.0] * 9, 3.0)
    assert too_short is False

    too_long, _, _ = validate_runtime_budget([10.0] * 9, 3.0)
    assert too_long is False


def test_compute_timing_plan_missing_audio_fails(tmp_path: Path) -> None:
    sb = load_storyboard()
    settings = load_settings()
    with pytest.raises(FileNotFoundError, match="Missing narration audio"):
        compute_timing_plan(sb, settings, narration_dir=tmp_path, use_targets_if_missing=False)


def test_compute_timing_plan_measures_wavs(tmp_path: Path) -> None:
    sb = load_storyboard()
    settings = load_settings()
    for i in range(1, 10):
        _make_silent_wav(tmp_path / f"shot_{i:02d}.wav", 7.8)

    timings, report = compute_timing_plan(sb, settings, narration_dir=tmp_path)
    assert len(timings) == 9
    assert report["valid"] is True
    assert 60.0 <= report["total_film_seconds"] <= 90.0
    assert report["end_card_seconds"] == 3.0
