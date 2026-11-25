"""Tests for English subtitle wrapping, timing alignment, and end-card non-overlap."""

from __future__ import annotations

from pathlib import Path

from lib.config import load_settings, load_storyboard
from pipeline.subtitles import generate_subtitle_files, wrap_subtitle_lines
from pipeline.timing import compute_timing_plan


def test_wrap_subtitle_lines_respects_limits() -> None:
    text = "Today's journey begins at the threshold, not for me, but for the child I have yet to meet."
    lines = wrap_subtitle_lines(text, max_chars=40, max_lines=2)
    assert 1 <= len(lines) <= 2


def test_generated_subtitles_do_not_overlap_end_card(tmp_path: Path) -> None:
    sb = load_storyboard()
    settings = load_settings()
    timings, report = compute_timing_plan(sb, settings, use_targets_if_missing=True)
    srt_path, ass_path = generate_subtitle_files(sb, timings, settings, output_dir=tmp_path)

    assert srt_path.exists()
    assert ass_path.exists()
    ass_text = ass_path.read_text(encoding="utf-8")
    assert ass_text.count("Dialogue:") == 9
    assert report["total_shots_seconds"] < report["total_film_seconds"]
