"""Stages 3 & 4: Character reference candidates and 9 cinematic keyframes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lib.caching import CacheManager, compute_file_hash
from lib.config import ROOT_DIR, ProjectPaths, get_project_paths, load_settings, load_storyboard, save_storyboard
from lib.logging import get_logger, log_run
from providers import image as image_provider

logger = get_logger()


def generate_character_references(
    *,
    force: bool = False,
    storyboard: dict[str, Any] | None = None,
    paths: ProjectPaths | None = None,
) -> Path:
    """Generate character reference candidates and select/return the approved reference."""
    settings = load_settings()
    sb = storyboard or load_storyboard()
    p = paths or get_project_paths(title=sb["title"])
    p.ensure_dirs()
    cf_cfg = settings["providers"]["cloudflare"]
    model = cf_cfg["image_model"]
    fallback_model = cf_cfg.get("fallback_image_model", model)
    width = int(cf_cfg["width"])
    height = int(cf_cfg["height"])
    num_steps = int(cf_cfg["num_steps"])
    n_candidates = int(cf_cfg.get("character_candidates", 4))

    char_dir = p.character_dir
    char_dir.mkdir(parents=True, exist_ok=True)
    approved_path = char_dir / "approved_reference.png"

    if approved_path.exists() and not force:
        logger.info("CACHED approved character reference: %s", approved_path.name)
        return approved_path

    cache = CacheManager(cache_dir=p.cache_dir)
    base_prompt = (
        f"Character reference sheet portrait of {sb['character_description']} "
        f"Standing calmly in soft natural morning light, centered, neutral background, no text. "
        f"{sb['style_block']}"
    )

    candidate_paths: list[Path] = []
    for idx in range(1, n_candidates + 1):
        cand_path = char_dir / f"candidate_{idx}.png"
        seed = 104000 + idx
        inputs = {
            "candidate": idx,
            "prompt": base_prompt,
            "model": model,
            "seed": seed,
            "width": width,
            "height": height,
        }
        hit, cache_key, _ = cache.check(
            stage="character",
            item_id=f"candidate_{idx}",
            inputs=inputs,
            output_path=cand_path,
            force=force,
        )
        if hit:
            logger.info("CACHED character candidate %d", idx)
            candidate_paths.append(cand_path)
            continue

        res = image_provider.generate_keyframe_image(
            base_prompt,
            cand_path,
            model=model,
            fallback_model=fallback_model,
            seed=seed,
            width=width,
            height=height,
            num_steps=num_steps,
        )
        cache.save(
            stage="character",
            item_id=f"candidate_{idx}",
            cache_key=cache_key,
            output_path=cand_path,
            metadata={"seed": seed, "model": res.model},
        )
        log_run(
            stage="character_reference",
            shot_id=f"char_{idx}",
            provider=res.provider,
            model=res.model,
            parameters={"width": width, "height": height, "num_steps": num_steps},
            seed=seed,
            input_hashes=[cache_key],
            latency_seconds=res.latency_seconds,
            status="GENERATED",
            output_path=cand_path,
        )
        logger.info("GENERATED character candidate %d (%.2fs)", idx, res.latency_seconds)
        candidate_paths.append(cand_path)

    # Default selection: candidate 1 (user can replace approved_reference.png manually anytime)
    if candidate_paths:
        approved_path.write_bytes(candidate_paths[0].read_bytes())
        logger.info("Selected %s as approved character reference.", candidate_paths[0].name)

    return approved_path


def run_keyframes(
    *,
    storyboard_path: Path | None = None,
    shot_filter: int | None = None,
    force: bool = False,
) -> dict[int, str]:
    """Generate all 9 (or a single) cinematic keyframe(s) with content-hash caching."""
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()
    cf_cfg = settings["providers"]["cloudflare"]
    model = cf_cfg["image_model"]
    fallback_model = cf_cfg.get("fallback_image_model", model)
    width = int(cf_cfg["width"])
    height = int(cf_cfg["height"])
    num_steps = int(cf_cfg["num_steps"])

    use_char_ref = storyboard.get("config", {}).get("use_character_reference", True)
    if use_char_ref:
        ref_path: Path | None = generate_character_references(force=False, storyboard=storyboard, paths=paths)
        ref_hash = compute_file_hash(ref_path)
    else:
        ref_path = None
        ref_hash = "NONE"

    kf_dir = paths.keyframes_dir
    kf_dir.mkdir(parents=True, exist_ok=True)
    cache = CacheManager(cache_dir=paths.cache_dir)
    statuses: dict[int, str] = {}

    for shot in storyboard["shots"]:
        sid = int(shot["id"])
        if shot_filter is not None and sid != shot_filter:
            statuses[sid] = "SKIPPED"
            continue

        out_path = kf_dir / f"shot_{sid:02d}.png"
        full_prompt = f"{shot['image_prompt']} {storyboard['style_block']}"
        seed = int(shot["seed"])

        inputs = {
            "shot_id": sid,
            "prompt": full_prompt,
            "model": model,
            "seed": seed,
            "width": width,
            "height": height,
            "num_steps": num_steps,
            "ref_hash": ref_hash,
        }
        hit, cache_key, _ = cache.check(
            stage="keyframes",
            item_id=f"shot_{sid:02d}",
            inputs=inputs,
            output_path=out_path,
            force=force,
        )
        if hit:
            logger.info("CACHED keyframe shot %d", sid)
            statuses[sid] = "CACHED"
            continue

        try:
            res = image_provider.generate_keyframe_image(
                full_prompt,
                out_path,
                model=model,
                fallback_model=fallback_model,
                seed=seed,
                width=width,
                height=height,
                num_steps=num_steps,
                reference_image_path=ref_path,
            )
            shot["status"] = "keyframed"
            shot["generation_metadata"]["keyframe_model"] = res.model
            shot["generation_metadata"]["keyframe_seed"] = seed
            cache.save(
                stage="keyframes",
                item_id=f"shot_{sid:02d}",
                cache_key=cache_key,
                output_path=out_path,
                metadata={"model": res.model, "seed": seed},
            )
            log_run(
                stage="keyframes",
                shot_id=sid,
                provider=res.provider,
                model=res.model,
                parameters={"width": width, "height": height, "num_steps": num_steps},
                seed=seed,
                input_hashes=[cache_key, ref_hash],
                latency_seconds=res.latency_seconds,
                status="GENERATED",
                output_path=out_path,
            )
            logger.info("GENERATED keyframe shot %d (%.2fs)", sid, res.latency_seconds)
            statuses[sid] = "GENERATED"
        except Exception as exc:
            log_run(
                stage="keyframes",
                shot_id=sid,
                provider="cloudflare",
                model=model,
                seed=seed,
                input_hashes=[cache_key],
                status="FAILED",
                error_type=type(exc).__name__,
                error_message=str(exc),
            )
            logger.error("FAILED keyframe shot %d: %s", sid, exc)
            statuses[sid] = "FAILED"
            raise

    save_storyboard(storyboard, storyboard_path)
    return statuses
