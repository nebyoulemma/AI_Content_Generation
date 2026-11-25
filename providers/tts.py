"""TTS provider facade."""

from __future__ import annotations

from pathlib import Path

from lib.providers import TTSResult
from lib.retry import ProviderError
from providers import gemini


def synthesize_narration(
    text: str,
    output_path: Path,
    *,
    voice_name: str = "Aoede",
    model: str = "gemini-2.5-flash-preview-tts",
    fallback_model: str = "gemini-3.8-flash-tts",
    style_instruction: str | None = None,
) -> TTSResult:
    """Synthesize narration audio via the configured TTS provider with fallback model."""
    try:
        return gemini.generate_tts(
            text=text,
            output_path=output_path,
            voice_name=voice_name,
            model=model,
            style_instruction=style_instruction,
        )
    except ProviderError:
        if fallback_model and fallback_model != model:
            return gemini.generate_tts(
                text=text,
                output_path=output_path,
                voice_name=voice_name,
                model=fallback_model,
                style_instruction=style_instruction,
            )
        raise
