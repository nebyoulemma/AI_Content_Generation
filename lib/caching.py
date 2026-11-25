"""Content-hash caching per stage and per shot."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lib.config import ROOT_DIR


def compute_content_hash(payload: Any) -> str:
    """Compute a deterministic SHA-256 hex digest for JSON-serializable inputs."""
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def compute_file_hash(path: Path) -> str:
    """Compute SHA-256 hex digest of a file's contents, or 'MISSING' if absent."""
    if not path.exists() or not path.is_file():
        return "MISSING"
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class CacheResult:
    """Result of checking or updating a cached artifact."""

    hit: bool
    status: str  # CACHED | GENERATED | SKIPPED | FAILED | FALLBACK
    cache_key: str
    output_path: Path
    metadata: dict[str, Any]


class CacheManager:
    """Manages per-stage, per-shot content-hash cache manifests."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self.cache_dir = cache_dir or (ROOT_DIR / "cache")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _manifest_path(self, stage: str, item_id: str) -> Path:
        stage_dir = self.cache_dir / stage
        stage_dir.mkdir(parents=True, exist_ok=True)
        return stage_dir / f"{item_id}.json"

    def check(
        self,
        *,
        stage: str,
        item_id: str,
        inputs: dict[str, Any],
        output_path: Path,
        force: bool = False,
    ) -> tuple[bool, str, dict[str, Any] | None]:
        """Return (is_hit, cache_key, existing_metadata)."""
        cache_key = compute_content_hash(inputs)
        if force:
            return False, cache_key, None

        manifest_path = self._manifest_path(stage, item_id)
        if not manifest_path.exists() or not output_path.exists():
            return False, cache_key, None

        if output_path.stat().st_size == 0:
            return False, cache_key, None

        try:
            with manifest_path.open("r", encoding="utf-8") as f:
                manifest = json.load(f)
        except (OSError, json.JSONDecodeError):
            return False, cache_key, None

        if manifest.get("cache_key") == cache_key:
            return True, cache_key, manifest
        return False, cache_key, None

    def save(
        self,
        *,
        stage: str,
        item_id: str,
        cache_key: str,
        output_path: Path,
        metadata: dict[str, Any] | None = None,
    ) -> Path:
        """Persist cache manifest after successful artifact generation."""
        manifest_path = self._manifest_path(stage, item_id)
        payload = {
            "stage": stage,
            "item_id": item_id,
            "cache_key": cache_key,
            "output_path": str(output_path),
            "output_hash": compute_file_hash(output_path),
            "metadata": metadata or {},
        }
        with manifest_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return manifest_path

    def clear(self, stage: str | None = None) -> int:
        """Remove cache manifests for a specific stage or all stages."""
        removed = 0
        target = self.cache_dir / stage if stage else self.cache_dir
        if not target.exists():
            return 0
        for p in target.rglob("*.json"):
            p.unlink(missing_ok=True)
            removed += 1
        return removed
