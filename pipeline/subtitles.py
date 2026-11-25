"""Stage 8: English subtitle generation (<= 2 lines, ~40 chars/line, safe area)."""

from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Any

from lib.config import ROOT_DIR, get_project_paths, load_settings, load_storyboard
from lib.logging import get_logger
from pipeline.timing import ShotTiming, compute_timing_plan

logger = get_logger()


def wrap_subtitle_lines(text: str, max_chars: int = 40, max_lines: int = 2) -> list[str]:
    """Wrap subtitle text into at most max_lines lines of ~max_chars width."""
    cleaned = " ".join(text.strip().split())
    lines = textwrap.wrap(cleaned, width=max_chars)
    if len(lines) <= max_lines:
        return lines
    # Re-wrap slightly wider if needed to stay within max_lines
    wider = textwrap.wrap(cleaned, width=max(max_chars + 8, len(cleaned) // max_lines + 4))
    if len(wider) <= max_lines:
        return wider
    return [wider[0], " ".join(wider[1:])]


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hrs, rem = divmod(ms, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs = int(round(seconds * 100))
    hrs, rem = divmod(cs, 360000)
    mins, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hrs:d}:{mins:02d}:{secs:02d}.{cs:02d}"


def generate_subtitle_files(
    storyboard: dict[str, Any],
    timings: list[ShotTiming],
    settings: dict[str, Any],
    *,
    output_dir: Path | None = None,
) -> tuple[Path, Path]:
    """Write both SRT and styled ASS subtitle files aligned to narration durations."""
    sub_dir = output_dir or (ROOT_DIR / "assets" / "subtitles")
    sub_dir.mkdir(parents=True, exist_ok=True)
    sub_cfg = settings["subtitles"]
    vid_cfg = settings["video"]

    max_chars = int(sub_cfg["max_chars_per_line"])
    max_lines = int(sub_cfg["max_lines"])
    font_name = sub_cfg["font_name"]
    font_size = int(sub_cfg["font_size"])
    margin_v = int(sub_cfg["margin_bottom"])
    margin_h = int(sub_cfg["margin_horizontal"])
    play_w = int(vid_cfg["width"])
    play_h = int(vid_cfg["height"])

    srt_path = sub_dir / "subtitles.srt"
    ass_path = sub_dir / "subtitles.ass"

    srt_blocks: list[str] = []
    ass_events: list[str] = []

    for shot, t in zip(storyboard["shots"], timings):
        lines = wrap_subtitle_lines(shot["subtitle_en"], max_chars=max_chars, max_lines=max_lines)
        # Subtitle starts slightly after shot start and ends strictly at narration end (never into end card)
        sub_start = round(t.start_seconds + 0.15, 3)
        sub_end = round(min(t.start_seconds + 0.15 + t.narration_duration, t.end_seconds - 0.1), 3)
        if sub_end <= sub_start:
            sub_end = round(t.end_seconds - 0.05, 3)

        srt_text = "\n".join(lines)
        srt_blocks.append(f"{t.shot_id}\n{_fmt_srt_time(sub_start)} --> {_fmt_srt_time(sub_end)}\n{srt_text}\n")

        ass_text = "\\N".join(lines)
        ass_events.append(
            f"Dialogue: 0,{_fmt_ass_time(sub_start)},{_fmt_ass_time(sub_end)},Default,,0,0,0,,{ass_text}"
        )

    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")

    ass_header = f"""[Script Info]
Title: A Mother's Journey
ScriptType: v4.00+
PlayResX: {play_w}
PlayResY: {play_h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},&H00F8F6F0,&H000000FF,&H00141414,&H80000000,0,0,0,0,100,100,0,0,1,2.5,1.0,2,{margin_h},{margin_h},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")
    logger.info("Subtitles written: %s and %s", srt_path.name, ass_path.name)
    return srt_path, ass_path


def run_subtitles(storyboard_path: Path | None = None) -> tuple[Path, Path]:
    """Generate subtitle files from current storyboard and measured narration timings."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    timings, _ = compute_timing_plan(storyboard, settings, narration_dir=paths.narration_dir)
    return generate_subtitle_files(storyboard, timings, settings, output_dir=paths.subtitles_dir)
