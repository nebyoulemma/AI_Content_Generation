# Failure & Recovery Journal

This journal records real environment, API, model, and pipeline issues encountered during development and production.

## 1. Windows Chocolatey Non-Admin Installation Lock (2026-11-25)

- **What happened:** `choco install ffmpeg make -y` failed with `Access to the path 'C:\ProgramData\chocolatey\.chocolatey' is denied`.
- **Resolution:** Added `imageio-ffmpeg==0.8.1` via `uv` and implemented `_probe_via_ffmpeg_stderr` in `lib/media.py` as an automatic fallback when `ffprobe` is absent, plus `scripts/heritage.ps1` as the native Windows PowerShell task runner.

## 2. Gemini SDK Default API Version Missing `speechConfig` (2026-11-25)

- **What happened:** `google-genai==3.6.1` defaulted to an API version that rejected `speechConfig` with `400 INVALID_ARGUMENT: Unknown name "speechConfig" at 'generation_config'`.
- **Resolution:** Verified `v1beta` and `v1alpha` endpoints; updated `providers/gemini.py:generate_tts` to pass `http_options={"api_version": "v1beta"}`, which succeeded immediately.

## 3. Gemini TTS Free-Tier 3 RPM & 10 RPD Limits + Error Substring Bug (2026-11-25)

- **What happened:** Shot 8 hit `429 RESOURCE_EXHAUSTED` (3 RPM limit) and was misclassified as a `403` error because the substring `"403"` matched inside `"29.740114031s"`. On retry, Shot 9 hit the **10 requests/day** free-tier cap on `gemini-2.5-flash-tts`.
- **Resolution:** Fixed `_classify_gemini_error` in `providers/gemini.py` to check `429`/`resource_exhausted` first and use word boundaries `\b(401|403)\b`. Preserved Shots 1–8 via cache, added `fallback_tts_model: "gemini-3.8-flash-tts"` in `config/settings.yaml` and `providers/tts.py`, and completed Shot 9 cleanly.

## 4. Cloudflare Workers AI `@cf/black-forest-labs/flux-2-klein-4b` Multipart Schema (2026-11-25)

- **What happened:** Initial JSON payload with `num_steps`, `width`, `height`, and `seed` failed with `400 AiError: Bad input: Additional or unevaluated properties`.
- **Resolution:** Queried Cloudflare's `/ai/models/schema` endpoint, confirmed `flux-2-klein-4b` requires `multipart/form-data` (`prompt` + optional `input_image_0`) while `flux-1-schnell` accepts `{"prompt", "steps"}`. Updated `providers/cloudflare.py` and generated all 4 character candidates and 9 keyframes cleanly.
