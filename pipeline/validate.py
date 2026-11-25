"""Stage: validate storyboard, environment configuration, and FFmpeg capabilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lib.config import ensure_project_dirs, get_credential_status, get_project_paths, load_settings, load_storyboard
from lib.logging import get_logger
from lib.media import check_ffmpeg_capabilities
from lib.validation import StoryboardValidationError, validate_storyboard

logger = get_logger()


def run_validate(storyboard_path: Path | None = None) -> dict[str, Any]:
    """Validate project directories, storyboard schema, credentials, and FFmpeg."""
    ensure_project_dirs()
    settings = load_settings()
    storyboard = load_storyboard(storyboard_path)
    paths = get_project_paths(storyboard_path, title=storyboard["title"])
    paths.ensure_dirs()

    try:
        warnings = validate_storyboard(storyboard)
    except StoryboardValidationError as exc:
        logger.error("Storyboard validation FAILED: %s", exc)
        raise

    creds = get_credential_status()
    ffmpeg_caps = check_ffmpeg_capabilities()

    logger.info("Storyboard '%s' validated successfully (9 shots).", storyboard["title"])
    logger.info(
        "Credentials present -> GEMINI_API_KEY=%s, CF_ACCOUNT_ID=%s, CF_API_TOKEN=%s, HF_TOKEN=%s (optional)",
        creds.gemini_api_key,
        creds.cf_account_id,
        creds.cf_api_token,
        creds.hf_token,
    )
    logger.info("FFmpeg capabilities all_supported=%s", ffmpeg_caps["all_supported"])
    for w in warnings:
        logger.warning(w)

    return {
        "storyboard_valid": True,
        "storyboard_path": str(paths.storyboard_path),
        "project_slug": paths.slug,
        "shot_count": len(storyboard["shots"]),
        "shot_9_address_variant": storyboard["config"].get("shot_9_address_variant"),
        "narrator_voice": storyboard["config"].get("narrator_voice"),
        "credentials": {
            "gemini_api_key": creds.gemini_api_key,
            "cf_account_id": creds.cf_account_id,
            "cf_api_token": creds.cf_api_token,
            "hf_token": creds.hf_token,
            "core_ready": creds.core_ready,
        },
        "ffmpeg": ffmpeg_caps,
        "settings_loaded": bool(settings),
    }
