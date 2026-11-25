"""Stages 9 & 10: Final film assembly, two-pass loudnorm, vertical & horizontal exports, and ffprobe validation."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from lib.config import ROOT_DIR, get_project_paths, load_settings, load_storyboard
from lib.logging import get_logger, log_run
from lib.media import get_media_info, run_ffmpeg
from lib.validation import ExportValidationResult, validate_runtime_budget
from pipeline.subtitles import generate_subtitle_files
from pipeline.timing import ShotTiming, compute_timing_plan

logger = get_logger()


def _create_end_card_image(
    output_path: Path,
    *,
    width: int = 1080,
    height: int = 1920,
    text: str = "Made with AI",
    subtitle: str = "A Mother's Journey",
) -> Path:
    """Render a clean, warm minimalist AI disclosure end-card PNG using Pillow."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), color=(18, 16, 15))
    draw = ImageDraw.Draw(img)

    try:
        font_main = ImageFont.truetype("arial.ttf", size=int(width * 0.052))
        font_sub = ImageFont.truetype("arial.ttf", size=int(width * 0.028))
    except OSError:
        font_main = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    cx, cy = width // 2, height // 2
    draw.text((cx, cy - 28), text, fill=(242, 235, 224), font=font_main, anchor="mm")
    draw.text((cx, cy + 36), subtitle, fill=(185, 165, 145), font=font_sub, anchor="mm")
    img.save(output_path, format="PNG")
    return output_path


def _build_full_audio_mix(
    timings: list[ShotTiming],
    score_path: Path,
    end_card_seconds: float,
    total_duration: float,
    settings: dict[str, Any],
    work_dir: Path,
) -> tuple[Path, dict[str, float | None]]:
    """Build narration track, duck music under narration, and apply two-pass loudnorm."""
    audio_cfg = settings["audio"]
    duck = audio_cfg["ducking"]
    sr = int(audio_cfg["sample_rate"])

    # 1. Concatenate narration WAVs with exact shot padding + silent end-card tail
    narration_full = work_dir / "narration_full.wav"
    inputs: list[str] = []
    filters: list[str] = []
    for idx, t in enumerate(timings):
        if not t.narration_path.exists():
            raise FileNotFoundError(f"Missing narration WAV for shot {t.shot_id}: {t.narration_path}")
        inputs.extend(["-i", str(t.narration_path)])
        pad_dur = max(0.0, t.shot_duration - t.narration_duration)
        filters.append(
            f"[{idx}:a]aresample={sr},aformat=channel_layouts=stereo,apad=pad_dur={pad_dur:.3f},atrim=0:{t.shot_duration:.3f}[n{idx}]"
        )

    concat_tags = "".join(f"[n{i}]" for i in range(len(timings)))
    filters.append(f"{concat_tags}concat=n={len(timings)}:v=0:a=1[narr_shots]")
    filters.append(
        f"[narr_shots]apad=pad_dur={end_card_seconds:.3f},atrim=0:{total_duration:.3f}[nout]"
    )

    run_ffmpeg(
        [
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[nout]",
            "-c:a",
            "pcm_s16le",
            str(narration_full),
        ]
    )

    # 2. Sidechain ducking + mix
    mixed_raw = work_dir / "mixed_raw.wav"
    threshold = duck["threshold"]
    ratio = duck["ratio"]
    attack = duck["attack_ms"]
    release = duck["release_ms"]
    fade_out_start = max(0.0, total_duration - end_card_seconds)

    duck_filter = (
        f"[1:a]aresample={sr},aformat=channel_layouts=stereo,atrim=0:{total_duration:.3f},"
        f"afade=t=out:st={fade_out_start:.3f}:d={end_card_seconds:.3f},volume=0.55[mus];"
        f"[0:a]asplit=2[narr_sc][narr_mix];"
        f"[mus][narr_sc]sidechaincompress=threshold={threshold}:ratio={ratio}:attack={attack}:release={release}[ducked];"
        f"[narr_mix][ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mix]"
    )
    run_ffmpeg(
        [
            "-i",
            str(narration_full),
            "-i",
            str(score_path),
            "-filter_complex",
            duck_filter,
            "-map",
            "[mix]",
            "-c:a",
            "pcm_s16le",
            str(mixed_raw),
        ]
    )

    # 3. Two-pass loudnorm (-14 LUFS, -1 dBTP)
    target_i = float(audio_cfg["target_lufs"])
    target_tp = float(audio_cfg["target_tp"])
    target_lra = float(audio_cfg["target_lra"])

    pass1 = run_ffmpeg(
        [
            "-i",
            str(mixed_raw),
            "-af",
            f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
            "-f",
            "null",
            "-",
        ]
    )
    stderr_text = pass1.stderr
    json_match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_text, re.DOTALL)
    measured: dict[str, float | None] = {"integrated_lufs": None, "true_peak_dbtp": None}

    mixed_norm = work_dir / "mixed_norm.wav"
    if json_match:
        stats = json.loads(json_match.group(0))
        ln_filter = (
            f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}:linear=true:print_format=json"
        )
        pass2 = run_ffmpeg(
            [
                "-i",
                str(mixed_raw),
                "-af",
                ln_filter,
                "-ar",
                str(sr),
                "-c:a",
                "pcm_s16le",
                str(mixed_norm),
            ]
        )
        m2 = re.search(r"\{[^{}]*\"output_i\"[^{}]*\}", pass2.stderr, re.DOTALL)
        if m2:
            out_stats = json.loads(m2.group(0))
            measured["integrated_lufs"] = float(out_stats["output_i"])
            measured["true_peak_dbtp"] = float(out_stats["output_tp"])
    else:
        run_ffmpeg(
            [
                "-i",
                str(mixed_raw),
                "-af",
                f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}",
                "-ar",
                str(sr),
                "-c:a",
                "pcm_s16le",
                str(mixed_norm),
            ]
        )

    return mixed_norm, measured


def _validate_export(
    path: Path,
    *,
    expected_w: int,
    expected_h: int,
    min_dur: float,
    max_dur: float,
    loudness: dict[str, float | None],
    subtitles_present: bool,
    end_card_present: bool,
) -> ExportValidationResult:
    """Inspect exported MP4 with ffprobe and enforce all constraints."""
    errors: list[str] = []
    info = get_media_info(path)

    if not info.has_video:
        errors.append("Missing video stream.")
    if not info.has_audio:
        errors.append("Missing audio stream.")
    if info.width != expected_w or info.height != expected_h:
        errors.append(f"Unexpected resolution: {info.width}x{info.height} (expected {expected_w}x{expected_h}).")
    if info.duration_seconds < min_dur or info.duration_seconds > max_dur:
        errors.append(
            f"Duration {info.duration_seconds:.2f}s outside required [{min_dur}, {max_dur}]s."
        )
    if not subtitles_present:
        errors.append("Subtitles not generated.")
    if not end_card_present:
        errors.append("End card not included.")

    return ExportValidationResult(
        valid=len(errors) == 0,
        path=path,
        duration_seconds=info.duration_seconds,
        width=info.width,
        height=info.height,
        fps=info.fps,
        video_codec=info.video_codec,
        audio_codec=info.audio_codec,
        audio_sample_rate=info.audio_sample_rate,
        integrated_lufs=loudness.get("integrated_lufs"),
        true_peak_dbtp=loudness.get("true_peak_dbtp"),
        subtitles_present=subtitles_present,
        end_card_present=end_card_present,
        errors=errors,
    )


def run_assemble(storyboard_path: Path | None = None) -> dict[str, Any]:
    """Assemble vertical and horizontal exports and validate both with ffprobe."""
    t0 = time.perf_counter()
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    timings, timing_report = compute_timing_plan(storyboard, settings, narration_dir=paths.narration_dir)
    if not timing_report["valid"]:
        raise ValueError(f"Runtime budget invalid: {timing_report['message']}")

    _, ass_path = generate_subtitle_files(storyboard, timings, settings, output_dir=paths.subtitles_dir)

    vid_cfg = settings["video"]
    audio_cfg = settings["audio"]
    w, h, fps = int(vid_cfg["width"]), int(vid_cfg["height"]), int(vid_cfg["fps"])
    hw, hh = int(vid_cfg["horizontal_width"]), int(vid_cfg["horizontal_height"])
    h_mode = vid_cfg.get("horizontal_mode", "pillarbox")
    end_card_sec = float(storyboard["config"]["end_card_seconds"])
    total_dur = float(timing_report["total_film_seconds"])

    shots_dir = paths.shots_dir
    score_path = paths.music_dir / "score.wav"
    if not score_path.exists():
        raise FileNotFoundError(f"Music score not found: {score_path}. Run music stage first.")

    work_dir = paths.previews_dir / "assembly_tmp"
    work_dir.mkdir(parents=True, exist_ok=True)

    # End card clip
    end_card_png = work_dir / "end_card.png"
    _create_end_card_image(
        end_card_png,
        width=w,
        height=h,
        text=storyboard["config"]["end_card_text"],
        subtitle=storyboard["title"],
    )
    end_card_mp4 = work_dir / "end_card.mp4"
    run_ffmpeg(
        [
            "-loop",
            "1",
            "-i",
            str(end_card_png),
            "-t",
            f"{end_card_sec:.3f}",
            "-vf",
            f"fps={fps},format=yuv420p,fade=t=in:st=0:d=0.4",
            "-c:v",
            "libx264",
            "-preset",
            vid_cfg["preset"],
            "-crf",
            str(vid_cfg["crf"]),
            "-an",
            str(end_card_mp4),
        ]
    )

    # Concatenate 9 shots + end card with concat demuxer
    concat_list = work_dir / "concat.txt"
    lines: list[str] = []
    for t in timings:
        clip = shots_dir / f"shot_{t.shot_id:02d}.mp4"
        if not clip.exists():
            raise FileNotFoundError(f"Missing shot video: {clip}")
        lines.append(f"file '{clip.resolve().as_posix()}'")
    lines.append(f"file '{end_card_mp4.resolve().as_posix()}'")
    concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")

    silent_video = work_dir / "video_concat.mp4"
    run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c:v",
            "libx264",
            "-preset",
            vid_cfg["preset"],
            "-crf",
            str(vid_cfg["crf"]),
            "-r",
            str(fps),
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(silent_video),
        ]
    )

    # Audio mix & two-pass loudnorm
    mixed_audio, loudness = _build_full_audio_mix(
        timings, score_path, end_card_sec, total_dur, settings, work_dir
    )

    # Burn subtitles & export vertical master (1080x1920)
    vert_out = paths.vertical_dir / f"{paths.export_basename}_vertical.mp4"
    vert_out.parent.mkdir(parents=True, exist_ok=True)
    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")

    run_ffmpeg(
        [
            "-i",
            str(silent_video),
            "-i",
            str(mixed_audio),
            "-vf",
            f"ass='{ass_escaped}'",
            "-c:v",
            "libx264",
            "-preset",
            vid_cfg["preset"],
            "-crf",
            str(vid_cfg["crf"]),
            "-r",
            str(fps),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            audio_cfg["codec"],
            "-b:a",
            audio_cfg["bitrate"],
            "-ar",
            str(audio_cfg["sample_rate"]),
            "-movflags",
            "+faststart",
            "-shortest",
            str(vert_out),
        ]
    )

    # Export horizontal version (1920x1080)
    horiz_out = paths.horizontal_dir / f"{paths.export_basename}_horizontal.mp4"
    horiz_out.parent.mkdir(parents=True, exist_ok=True)
    if h_mode == "crop":
        h_filter = f"scale={hw}:-2,crop={hw}:{hh},setsar=1"
    else:
        # Blurred-background pillarbox preserving full vertical frame & subtitles
        h_filter = (
            f"split[bg][fg];"
            f"[bg]scale={hw}:{hh}:force_original_aspect_ratio=increase,crop={hw}:{hh},boxblur=25:5[bg_blur];"
            f"[fg]scale=-2:{hh}[fg_scaled];"
            f"[bg_blur][fg_scaled]overlay=(W-w)/2:(H-h)/2,setsar=1"
        )

    run_ffmpeg(
        [
            "-i",
            str(vert_out),
            "-filter_complex",
            h_filter,
            "-c:v",
            "libx264",
            "-preset",
            vid_cfg["preset"],
            "-crf",
            str(vid_cfg["crf"]),
            "-r",
            str(fps),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(horiz_out),
        ]
    )

    min_d = float(storyboard["config"]["min_duration_seconds"])
    max_d = float(storyboard["config"]["max_duration_seconds"])
    v_res = _validate_export(
        vert_out,
        expected_w=w,
        expected_h=h,
        min_dur=min_d,
        max_dur=max_d,
        loudness=loudness,
        subtitles_present=ass_path.exists(),
        end_card_present=end_card_mp4.exists(),
    )
    h_res = _validate_export(
        horiz_out,
        expected_w=hw,
        expected_h=hh,
        min_dur=min_d,
        max_dur=max_d,
        loudness=loudness,
        subtitles_present=ass_path.exists(),
        end_card_present=end_card_mp4.exists(),
    )

    report_data = {
        "valid": v_res.valid and h_res.valid,
        "vertical": v_res.__dict__ | {"path": str(v_res.path)},
        "horizontal": h_res.__dict__ | {"path": str(h_res.path)},
    }
    val_report_path = paths.reports_dir / "export-validation.json"
    val_report_path.parent.mkdir(parents=True, exist_ok=True)
    val_report_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

    latency = time.perf_counter() - t0
    log_run(
        stage="assemble",
        shot_id="all",
        provider="ffmpeg",
        model="h264_aac_loudnorm",
        parameters={"horizontal_mode": h_mode, "fps": fps},
        latency_seconds=latency,
        status="GENERATED" if report_data["valid"] else "FAILED",
        output_path=vert_out,
    )

    if not report_data["valid"]:
        raise RuntimeError(f"Export validation failed: {report_data}")

    logger.info(
        "FINAL EXPORTS VALIDATED: vertical=%.2fs (%dx%d), horizontal=%.2fs (%dx%d), LUFS=%s",
        v_res.duration_seconds,
        v_res.width,
        v_res.height,
        h_res.duration_seconds,
        h_res.width,
        h_res.height,
        loudness.get("integrated_lufs"),
    )
    return report_data
