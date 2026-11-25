"""Tests for content-hash caching and invalidation."""

from __future__ import annotations

from pathlib import Path

from lib.caching import CacheManager


def test_cache_hit_and_invalidation(tmp_path: Path) -> None:
    cache = CacheManager(cache_dir=tmp_path / "cache")
    asset = tmp_path / "shot_04.png"
    asset.write_bytes(b"fake-png-bytes")

    inputs_v1 = {"shot_id": 4, "prompt": "Mother walking in Addis Ababa", "seed": 104104}
    hit, key1, _ = cache.check(stage="keyframes", item_id="shot_04", inputs=inputs_v1, output_path=asset)
    assert hit is False

    cache.save(stage="keyframes", item_id="shot_04", cache_key=key1, output_path=asset)

    # Same inputs -> CACHED
    hit2, key2, _ = cache.check(stage="keyframes", item_id="shot_04", inputs=inputs_v1, output_path=asset)
    assert hit2 is True
    assert key2 == key1

    # Changed prompt -> INVALIDATED
    inputs_v2 = {"shot_id": 4, "prompt": "Mother walking in busy market", "seed": 104104}
    hit3, key3, _ = cache.check(stage="keyframes", item_id="shot_04", inputs=inputs_v2, output_path=asset)
    assert hit3 is False
    assert key3 != key1

    # Force bypass -> INVALIDATED
    hit4, _, _ = cache.check(
        stage="keyframes", item_id="shot_04", inputs=inputs_v1, output_path=asset, force=True
    )
    assert hit4 is False
