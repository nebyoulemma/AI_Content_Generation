"""Google Gemini (AI Studio) text and TTS provider."""

from __future__ import annotations

import base64
import time
import wave
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from lib.config import get_secret
from lib.providers import TTSResult, TextGenResult
from lib.retry import PermanentProviderError, RetryableProviderError, with_retry


def _classify_gemini_error(exc: Exception) -> Exception:
    import re

    msg = str(exc).lower()
    if any(k in msg for k in ("429", "resource_exhausted", "quota", "rate", "503", "500", "timeout", "timed out", "connection")):
        return RetryableProviderError(f"Gemini transient/rate error: {exc}")
    if any(k in msg for k in ("api_key_invalid", "permission_denied", "unauthenticated")) or re.search(r"\b(401|403)\b", msg):
        return PermanentProviderError(f"Gemini authentication/permission error: {exc}")
    if "not found" in msg or "is not supported" in msg or re.search(r"\b404\b", msg):
        return PermanentProviderError(f"Gemini model/endpoint unavailable: {exc}")
    return RetryableProviderError(f"Gemini error: {exc}")


def _get_client(api_version: str | None = None) -> genai.Client:
    api_key = get_secret("GEMINI_API_KEY")
    if api_version:
        return genai.Client(api_key=api_key, http_options={"api_version": api_version})
    return genai.Client(api_key=api_key)


def list_models() -> list[str]:
    """List available Gemini model IDs for verification."""
    client = _get_client()
    return [m.name for m in client.models.list()]


def generate_text(
    prompt: str,
    *,
    model: str = "gemini-2.5-flash",
    system_instruction: str | None = None,
    temperature: float = 0.4,
) -> TextGenResult:
    """Generate text using Google Gemini free-tier text model."""
    client = _get_client()
    config = types.GenerateContentConfig(
        temperature=temperature,
        system_instruction=system_instruction,
    )

    def _call() -> TextGenResult:
        t0 = time.perf_counter()
        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )
        except Exception as exc:
            raise _classify_gemini_error(exc) from exc
        latency = time.perf_counter() - t0
        text = (resp.text or "").strip()
        if not text:
            raise RetryableProviderError("Gemini returned empty text response.")
        return TextGenResult(
            text=text,
            model=model,
            provider="gemini",
            latency_seconds=latency,
        )

    return with_retry(_call, max_attempts=3, base_delay=15.0, max_delay=35.0)


def _write_pcm_wav(pcm_bytes: bytes, output_path: Path, sample_rate: int = 24000) -> None:
    """Write raw 16-bit mono PCM bytes to a standard WAV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def generate_tts(
    text: str,
    output_path: Path,
    *,
    voice_name: str = "Aoede",
    model: str = "gemini-2.5-flash-preview-tts",
    style_instruction: str | None = None,
) -> TTSResult:
    """Generate Amharic speech WAV using Gemini TTS."""
    client = _get_client(api_version="v1beta")
    prompt_text = f"{style_instruction}\n\n{text}" if style_instruction else text

    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
            )
        ),
    )

    def _call() -> TTSResult:
        t0 = time.perf_counter()
        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt_text,
                config=config,
            )
        except Exception as exc:
            raise _classify_gemini_error(exc) from exc
        latency = time.perf_counter() - t0

        audio_bytes: bytes | None = None
        mime_type = "audio/L16;rate=24000"
        candidates = getattr(resp, "candidates", None) or []
        for cand in candidates:
            content = getattr(cand, "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    raw = inline.data
                    audio_bytes = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
                    mime_type = getattr(inline, "mime_type", mime_type) or mime_type
                    break
            if audio_bytes:
                break

        if not audio_bytes:
            raise RetryableProviderError("Gemini TTS returned no audio payload.")

        if "wav" in mime_type.lower():
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(audio_bytes)
        else:
            _write_pcm_wav(audio_bytes, output_path, sample_rate=24000)

        with wave.open(str(output_path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            duration = round(frames / float(rate), 4) if rate > 0 else 0.0

        return TTSResult(
            audio_path=output_path,
            duration_seconds=duration,
            voice=voice_name,
            model=model,
            provider="gemini",
            latency_seconds=latency,
        )

    return with_retry(_call, max_attempts=3, base_delay=15.0, max_delay=35.0)
