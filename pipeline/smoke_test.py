"""Non-destructive provider and tool smoke tests."""

from __future__ import annotations

import time
from typing import Any

from lib.config import get_credential_status, load_settings
from lib.logging import get_logger, log_run
from lib.media import check_ffmpeg_capabilities
from providers import cloudflare, gemini, kaggle

logger = get_logger()


def run_smoke_test() -> dict[str, Any]:
    """Verify local tools and live provider connectivity where credentials exist."""
    creds = get_credential_status()
    settings = load_settings()
    results: dict[str, Any] = {
        "ffmpeg": check_ffmpeg_capabilities(),
        "kaggle": kaggle.check_kaggle_status(),
        "gemini": {"status": "SKIPPED", "reason": "GEMINI_API_KEY not set"},
        "cloudflare": {"status": "SKIPPED", "reason": "CF_ACCOUNT_ID or CF_API_TOKEN not set"},
    }

    if creds.gemini_api_key:
        t0 = time.perf_counter()
        try:
            models = gemini.list_models()
            text_model = settings["providers"]["gemini"]["text_model"]
            tts_model = settings["providers"]["gemini"]["tts_model"]
            has_text = any(text_model in m for m in models)
            has_tts = any(tts_model in m for m in models)
            res = gemini.generate_text("Reply with OK.", model=text_model, temperature=0.0)
            results["gemini"] = {
                "status": "OK",
                "text_model": text_model,
                "text_model_listed": has_text,
                "tts_model": tts_model,
                "tts_model_listed": has_tts,
                "sample_reply": res.text[:40],
                "latency_seconds": round(res.latency_seconds, 3),
            }
            log_run(
                stage="smoke_test",
                shot_id=None,
                provider="gemini",
                model=text_model,
                latency_seconds=res.latency_seconds,
                status="OK",
            )
        except Exception as exc:
            latency = time.perf_counter() - t0
            results["gemini"] = {"status": "FAILED", "error": str(exc)}
            log_run(
                stage="smoke_test",
                shot_id=None,
                provider="gemini",
                model=settings["providers"]["gemini"]["text_model"],
                latency_seconds=latency,
                status="FAILED",
                error_type=type(exc).__name__,
                error_message=str(exc),
            )

    if creds.cf_account_id and creds.cf_api_token:
        t0 = time.perf_counter()
        try:
            cf_models = cloudflare.list_image_models()
            names = [m.get("name", "") for m in cf_models]
            target_model = settings["providers"]["cloudflare"]["image_model"]
            results["cloudflare"] = {
                "status": "OK",
                "image_models_count": len(names),
                "target_model": target_model,
                "target_model_available": target_model in names,
                "sample_models": [n for n in names if "flux" in n.lower()][:5],
            }
            log_run(
                stage="smoke_test",
                shot_id=None,
                provider="cloudflare",
                model=target_model,
                latency_seconds=time.perf_counter() - t0,
                status="OK",
            )
        except Exception as exc:
            latency = time.perf_counter() - t0
            results["cloudflare"] = {"status": "FAILED", "error": str(exc)}
            log_run(
                stage="smoke_test",
                shot_id=None,
                provider="cloudflare",
                model=settings["providers"]["cloudflare"]["image_model"],
                latency_seconds=latency,
                status="FAILED",
                error_type=type(exc).__name__,
                error_message=str(exc),
            )

    logger.info("Smoke test summary: ffmpeg=%s, gemini=%s, cloudflare=%s, kaggle=%s",
                results["ffmpeg"]["all_supported"],
                results["gemini"]["status"],
                results["cloudflare"]["status"],
                results["kaggle"]["status"])
    return results
