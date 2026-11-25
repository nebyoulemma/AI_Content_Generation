"""Stages 5 & 6: Moving shot rendering (preferring valid Wan 2.2 clips, defaulting to Ken Burns)."""

from __future__ import annotations

import shutil
import time

from pathlib import Path

from lib.caching import CacheManager, compute_file_hash
from lib.config import ROOT_DIR, get_project_paths, load_settings, load_storyboard, save_storyboard
from lib.logging import get_logger, log_run
from pipeline.timing import compute_timing_plan
from providers.video import render_ken_burns_shot, validate_wan_clip

logger = get_logger()


def run_shots(
    *,
    storyboard_path: Path | None = None,
    shot_filter: int | None = None,
    force: bool = False,
    draft: bool = False,
) -> dict[int, str]:
    """Render moving video clips for all 9 shots with content-hash caching."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    timings, _ = compute_timing_plan(
        storyboard, settings, narration_dir=paths.narration_dir, use_targets_if_missing=True
    )

    vid_cfg = settings["video"]
    width = 540 if draft else int(vid_cfg["width"])
    height = 960 if draft else int(vid_cfg["height"])
    fps = int(vid_cfg["fps"])

    kf_dir = paths.keyframes_dir
    shots_dir = paths.shots_dir
    shots_dir.mkdir(parents=True, exist_ok=True)
    cache = CacheManager(cache_dir=paths.cache_dir)
    statuses: dict[int, str] = {}

    for shot, timing in zip(storyboard["shots"], timings):
        sid = int(shot["id"])
        if shot_filter is not None and sid != shot_filter:
            statuses[sid] = "SKIPPED"
            continue

        kf_path = kf_dir / f"shot_{sid:02d}.png"
        out_path = shots_dir / f"shot_{sid:02d}.mp4"
        wan_path = shots_dir / f"wan_shot_{sid:02d}.mp4"
        preset = shot.get("generation_metadata", {}).get("ken_burns_preset", "slow_zoom_in")

        if validate_wan_clip(wan_path):
            shutil.copy2(wan_path, out_path)
            logger.info("USING Wan 2.2 clip for shot %d: %s", sid, wan_path.name)
            statuses[sid] = "GENERATED"
            continue

        kf_hash = compute_file_hash(kf_path)
        inputs = {
            "shot_id": sid,
            "keyframe_hash": kf_hash,
            "duration": timing.shot_duration,
            "preset": preset,
            "width": width,
            "height": height,
            "fps": fps,
        }
        hit, cache_key, _ = cache.check(
            stage="shots",
            item_id=f"shot_{sid:02d}",
            inputs=inputs,
            output_path=out_path,
            force=force,
        )
        if hit:
            logger.info("CACHED moving shot %d", sid)
            statuses[sid] = "CACHED"
            continue

        t0 = time.perf_counter()
        render_ken_burns_shot(
            kf_path,
            out_path,
            duration_seconds=timing.shot_duration,
            preset=preset,
            width=width,
            height=height,
            fps=fps,
        )
        latency = time.perf_counter() - t0
        shot["status"] = "motion_ready"
        cache.save(
            stage="shots",
            item_id=f"shot_{sid:02d}",
            cache_key=cache_key,
            output_path=out_path,
            metadata={"preset": preset, "duration": timing.shot_duration},
        )
        log_run(
            stage="shots",
            shot_id=sid,
            provider="ffmpeg",
            model="ken_burns_zoompan",
            parameters={"preset": preset, "width": width, "height": height, "fps": fps},
            input_hashes=[cache_key, kf_hash],
            latency_seconds=latency,
            status="FALLBACK",
            output_path=out_path,
        )
        logger.info("GENERATED Ken Burns shot %d (%.2fs, preset=%s)", sid, timing.shot_duration, preset)
        statuses[sid] = "GENERATED"

    save_storyboard(storyboard, storyboard_path)
    return statuses
