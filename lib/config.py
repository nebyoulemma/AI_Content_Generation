"""Configuration and environment management for The Heritage Short."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class CredentialStatus:
    """Presence status of external provider credentials (never holds secret values)."""

    gemini_api_key: bool
    cf_account_id: bool
    cf_api_token: bool
    hf_token: bool

    @property
    def core_ready(self) -> bool:
        """True if both Gemini and Cloudflare credentials are configured."""
        return self.gemini_api_key and self.cf_account_id and self.cf_api_token


def load_env(env_path: Path | None = None) -> None:
    """Load environment variables from .env without overriding existing process env."""
    target = env_path or (ROOT_DIR / ".env")
    if target.exists():
        load_dotenv(dotenv_path=target, override=False)


def get_credential_status() -> CredentialStatus:
    """Return boolean presence flags for configured credentials."""
    load_env()
    return CredentialStatus(
        gemini_api_key=bool(os.getenv("GEMINI_API_KEY", "").strip()),
        cf_account_id=bool(os.getenv("CF_ACCOUNT_ID", "").strip()),
        cf_api_token=bool(os.getenv("CF_API_TOKEN", "").strip()),
        hf_token=bool(os.getenv("HF_TOKEN", "").strip()),
    )


def get_secret(name: str) -> str:
    """Fetch a secret from environment; raises ValueError if missing."""
    load_env()
    val = os.getenv(name, "").strip()
    if not val:
        raise ValueError(f"Missing required environment variable: {name}")
    return val


def load_settings(settings_path: Path | None = None) -> dict[str, Any]:
    """Load YAML settings from config/settings.yaml."""
    path = settings_path or (ROOT_DIR / "config" / "settings.yaml")
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_storyboard(storyboard_path: Path | None = None) -> dict[str, Any]:
    """Load storyboard.json and apply Shot 9 address variant from env if set."""
    load_env()
    path = storyboard_path or (ROOT_DIR / "storyboard.json")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    variant = os.getenv("SHOT_9_ADDRESS_VARIANT", "").strip()
    if variant and variant in ("male", "female", "neutral"):
        data["config"]["shot_9_address_variant"] = variant
    else:
        variant = data.get("config", {}).get("shot_9_address_variant", "neutral")

    options = data.get("config", {}).get("shot_9_address_options", {})
    if variant in options:
        for shot in data.get("shots", []):
            if shot.get("id") == 9:
                shot["narration_am"] = options[variant]
                break

    return data


def save_storyboard(data: dict[str, Any], storyboard_path: Path | None = None) -> None:
    """Persist updated storyboard.json with deterministic formatting."""
    path = storyboard_path or (ROOT_DIR / "storyboard.json")
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def ensure_project_dirs() -> None:
    """Create required asset, cache, output, and report directories."""
    dirs = [
        ROOT_DIR / "assets" / "character",
        ROOT_DIR / "assets" / "keyframes",
        ROOT_DIR / "assets" / "narration",
        ROOT_DIR / "assets" / "music",
        ROOT_DIR / "assets" / "shots",
        ROOT_DIR / "assets" / "fonts",
        ROOT_DIR / "assets" / "subtitles",
        ROOT_DIR / "cache",
        ROOT_DIR / "outputs" / "previews",
        ROOT_DIR / "outputs" / "vertical",
        ROOT_DIR / "outputs" / "horizontal",
        ROOT_DIR / "outputs" / "final",
        ROOT_DIR / "reports",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
