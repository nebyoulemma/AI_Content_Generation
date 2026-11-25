"""Tests for fallback selection and export validation logic."""

from __future__ import annotations

from pathlib import Path

from providers.video import validate_wan_clip


def test_wan_clip_fallback_when_missing_or_empty(tmp_path: Path) -> None:
    missing = tmp_path / "wan_shot_01.mp4"
    assert validate_wan_clip(missing) is False

    empty = tmp_path / "wan_shot_02.mp4"
    empty.write_bytes(b"")
    assert validate_wan_clip(empty) is False
