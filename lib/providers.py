"""Shared provider interfaces and response contracts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class TextGenResult:
    """Result from a text generation / refinement call."""

    text: str
    model: str
    provider: str
    latency_seconds: float


@dataclass
class TTSResult:
    """Result from a text-to-speech call."""

    audio_path: Path
    duration_seconds: float
    voice: str
    model: str
    provider: str
    latency_seconds: float


@dataclass
class ImageGenResult:
    """Result from an image generation call."""

    image_path: Path
    model: str
    provider: str
    seed: int | None
    latency_seconds: float
    metadata: dict[str, Any]
