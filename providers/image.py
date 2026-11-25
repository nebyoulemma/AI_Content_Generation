"""Image generation provider facade with automatic fallback."""

from __future__ import annotations

from pathlib import Path

from lib.providers import ImageGenResult
from lib.retry import ProviderError
from providers import cloudflare


def generate_keyframe_image(
    prompt: str,
    output_path: Path,
    *,
    model: str = "@cf/black-forest-labs/flux-1-schnell",
    fallback_model: str = "@cf/black-forest-labs/flux-1-schnell",
    seed: int | None = None,
    width: int = 768,
    height: int = 1344,
    num_steps: int = 4,
    reference_image_path: Path | None = None,
) -> ImageGenResult:
    """Generate an image using primary Cloudflare model, falling back if needed."""
    try:
        return cloudflare.generate_image(
            prompt=prompt,
            output_path=output_path,
            model=model,
            seed=seed,
            width=width,
            height=height,
            num_steps=num_steps,
            reference_image_path=reference_image_path,
        )
    except ProviderError:
        if fallback_model and fallback_model != model:
            return cloudflare.generate_image(
                prompt=prompt,
                output_path=output_path,
                model=fallback_model,
                seed=seed,
                width=width,
                height=height,
                num_steps=num_steps,
                reference_image_path=None,
            )
        raise
