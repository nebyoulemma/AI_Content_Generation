"""Stage 7: Original instrumental music generation and candidate selection."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

from lib.caching import CacheManager
from lib.config import ROOT_DIR, get_project_paths, load_settings, load_storyboard
from lib.logging import get_logger, log_run
from providers.music import CANDIDATE_SCALES, generate_procedural_candidate

logger = get_logger()


def run_music(
    *,
    storyboard_path: Path | None = None,
    force: bool = False,
    selected_candidate: int = 1,
) -> Path:
    """Generate 3 original instrumental music candidates and select the primary score."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    music_dir = paths.music_dir
    music_dir.mkdir(parents=True, exist_ok=True)
    score_path = music_dir / "score.wav"

    ace_step_path = music_dir / "ace_step_selected.wav"
    if ace_step_path.exists() and ace_step_path.stat().st_size > 0 and not force:
        shutil.copy2(ace_step_path, score_path)
        logger.info("USING ACE-Step score: %s", ace_step_path.name)
        return score_path

    cache = CacheManager(cache_dir=paths.cache_dir)
    max_dur = float(storyboard["config"]["max_duration_seconds"]) + 2.0

    candidates: list[Path] = []
    for idx in (1, 2, 3):
        cand_path = music_dir / f"candidate_{idx}.wav"
        scale_name = CANDIDATE_SCALES[idx]["name"]
        inputs = {
            "candidate": idx,
            "scale": scale_name,
            "duration": max_dur,
            "direction": storyboard["music_direction"],
        }
        hit, cache_key, _ = cache.check(
            stage="music",
            item_id=f"candidate_{idx}",
            inputs=inputs,
            output_path=cand_path,
            force=force,
        )
        if hit:
            logger.info("CACHED music candidate %d (%s)", idx, scale_name)
            candidates.append(cand_path)
            continue

        t0 = time.perf_counter()
        generate_procedural_candidate(cand_path, candidate_index=idx, duration_seconds=max_dur)
        latency = time.perf_counter() - t0
        cache.save(
            stage="music",
            item_id=f"candidate_{idx}",
            cache_key=cache_key,
            output_path=cand_path,
            metadata={"scale": scale_name, "duration": max_dur},
        )
        log_run(
            stage="music",
            shot_id=None,
            provider="procedural_synth",
            model=f"ethiopian_pentatonic_{scale_name}",
            parameters={"candidate": idx, "duration": max_dur},
            input_hashes=[cache_key],
            latency_seconds=latency,
            status="FALLBACK",
            output_path=cand_path,
        )
        logger.info("GENERATED music candidate %d (%s, %.2fs)", idx, scale_name, latency)
        candidates.append(cand_path)

    chosen = candidates[selected_candidate - 1] if 1 <= selected_candidate <= len(candidates) else candidates[0]
    shutil.copy2(chosen, score_path)
    logger.info("Selected %s as active film score (%s).", chosen.name, score_path.name)
    return score_path
