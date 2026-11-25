"""Stage 2: Amharic TTS narration generation, voice comparison, and radio cut."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lib.caching import CacheManager
from lib.config import ROOT_DIR, get_project_paths, load_settings, load_storyboard, save_storyboard
from lib.logging import get_logger, log_run
from lib.media import run_ffmpeg
from pipeline.subtitles import generate_subtitle_files
from pipeline.timing import compute_timing_plan
from providers import tts

logger = get_logger()


def _resolve_voice(storyboard: dict[str, Any], settings: dict[str, Any]) -> str:
    gem_cfg = settings["providers"]["gemini"]
    narrator_voice = storyboard.get("config", {}).get("narrator_voice")
    if narrator_voice == "male":
        return gem_cfg.get("tts_male_voice", "Charon")
    return gem_cfg["tts_selected_voice"]


def compare_voices_on_shot_1(
    force: bool = False,
    *,
    storyboard_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Generate Shot 1 voice samples for candidate voices to compare naturalness."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    shot1 = storyboard["shots"][0]
    gem_cfg = settings["providers"]["gemini"]
    model = gem_cfg["tts_model"]
    fallback_model = gem_cfg.get("fallback_tts_model", model)
    style_inst = gem_cfg.get("tts_style_instruction")
    voices = gem_cfg.get("tts_voice_candidates", ["Aoede", "Kore", "Leda"])

    out_dir = paths.narration_dir / "voice_samples"
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    for voice in voices:
        out_path = out_dir / f"shot_01_{voice.lower()}.wav"
        if out_path.exists() and not force:
            logger.info("CACHED voice sample: %s", out_path.name)
            results.append({"voice": voice, "path": str(out_path), "status": "CACHED"})
            continue

        res = tts.synthesize_narration(
            shot1["narration_am"],
            out_path,
            voice_name=voice,
            model=model,
            fallback_model=fallback_model,
            style_instruction=style_inst,
        )
        log_run(
            stage="narration_voice_compare",
            shot_id=1,
            provider=res.provider,
            model=res.model,
            parameters={"voice": voice},
            latency_seconds=res.latency_seconds,
            status="GENERATED",
            output_path=out_path,
        )
        logger.info("GENERATED voice sample %s: %.2fs", voice, res.duration_seconds)
        results.append(
            {
                "voice": voice,
                "path": str(out_path),
                "duration_seconds": res.duration_seconds,
                "status": "GENERATED",
            }
        )
    return results


def run_narration(
    *,
    storyboard_path: Path | None = None,
    shot_filter: int | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Generate Amharic narration WAVs for all (or one) shot(s) with content-hash caching."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    cache = CacheManager(cache_dir=paths.cache_dir)
    gem_cfg = settings["providers"]["gemini"]
    model = gem_cfg["tts_model"]
    fallback_model = gem_cfg.get("fallback_tts_model", model)
    voice = _resolve_voice(storyboard, settings)
    style_inst = gem_cfg.get("tts_style_instruction")

    n_dir = paths.narration_dir
    n_dir.mkdir(parents=True, exist_ok=True)
    statuses: dict[int, str] = {}

    for shot in storyboard["shots"]:
        sid = int(shot["id"])
        if shot_filter is not None and sid != shot_filter:
            statuses[sid] = "SKIPPED"
            continue

        out_path = n_dir / f"shot_{sid:02d}.wav"
        inputs = {
            "shot_id": sid,
            "narration_am": shot["narration_am"],
            "model": model,
            "voice": voice,
            "style_instruction": style_inst,
        }
        hit, cache_key, manifest = cache.check(
            stage="narration",
            item_id=f"shot_{sid:02d}",
            inputs=inputs,
            output_path=out_path,
            force=force,
        )
        if hit and manifest:
            dur = manifest.get("metadata", {}).get("duration_seconds")
            if dur is not None:
                shot["measured_narration_duration"] = dur
            logger.info("CACHED narration shot %d (%s)", sid, out_path.name)
            statuses[sid] = "CACHED"
            continue

        try:
            res = tts.synthesize_narration(
                shot["narration_am"],
                out_path,
                voice_name=voice,
                model=model,
                fallback_model=fallback_model,
                style_instruction=style_inst,
            )
            shot["measured_narration_duration"] = round(res.duration_seconds, 3)
            shot["status"] = "narrated"
            cache.save(
                stage="narration",
                item_id=f"shot_{sid:02d}",
                cache_key=cache_key,
                output_path=out_path,
                metadata={"duration_seconds": res.duration_seconds, "voice": voice, "model": model},
            )
            log_run(
                stage="narration",
                shot_id=sid,
                provider=res.provider,
                model=res.model,
                parameters={"voice": voice},
                input_hashes=[cache_key],
                latency_seconds=res.latency_seconds,
                status="GENERATED",
                output_path=out_path,
            )
            logger.info("GENERATED narration shot %d: %.2fs", sid, res.duration_seconds)
            statuses[sid] = "GENERATED"
        except Exception as exc:
            log_run(
                stage="narration",
                shot_id=sid,
                provider="gemini",
                model=model,
                parameters={"voice": voice},
                input_hashes=[cache_key],
                status="FAILED",
                error_type=type(exc).__name__,
                error_message=str(exc),
            )
            logger.error("FAILED narration shot %d: %s", sid, exc)
            statuses[sid] = "FAILED"
            raise

    save_storyboard(storyboard, storyboard_path)
    return {"statuses": statuses}


def build_radio_cut(*, storyboard_path: Path | None = None) -> Path:
    """Build black-background audio + subtitle prototype (radio cut) for Test 1."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    timings, report = compute_timing_plan(storyboard, settings, narration_dir=paths.narration_dir)
    save_storyboard(storyboard, storyboard_path)
    _, ass_path = generate_subtitle_files(storyboard, timings, settings, output_dir=paths.subtitles_dir)

    out_dir = paths.previews_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    radio_path = out_dir / "radio_cut.mp4"

    vid_cfg = settings["video"]
    w, h, fps = int(vid_cfg["width"]), int(vid_cfg["height"]), int(vid_cfg["fps"])
    total_dur = report["total_shots_seconds"]

    # Build audio track by padding each narration wav to its exact shot_duration and concatenating
    concat_wav = out_dir / "radio_cut_audio.wav"
    inputs: list[str] = []
    filter_parts: list[str] = []
    for idx, t in enumerate(timings):
        inputs.extend(["-i", str(t.narration_path)])
        pad_dur = max(0.0, t.shot_duration - t.narration_duration)
        filter_parts.append(f"[{idx}:a]aresample=44100,apad=pad_dur={pad_dur:.3f},atrim=0:{t.shot_duration:.3f}[a{idx}]")

    concat_inputs = "".join(f"[a{i}]" for i in range(len(timings)))
    filter_parts.append(f"{concat_inputs}concat=n={len(timings)}:v=0:a=1[aout]")

    run_ffmpeg(
        [
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[aout]",
            "-c:a",
            "pcm_s16le",
            str(concat_wav),
        ]
    )

    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s={w}x{h}:r={fps}:d={total_dur:.3f}",
            "-i",
            str(concat_wav),
            "-vf",
            f"ass='{ass_escaped}'",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(radio_path),
        ]
    )
    concat_wav.unlink(missing_ok=True)
    logger.info("GENERATED radio cut: %s (%.2fs)", radio_path, total_dur)
    return radio_path
