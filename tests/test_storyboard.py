"""Tests for storyboard.json schema and semantic validation."""

from __future__ import annotations

import copy

from pathlib import Path

import pytest

from lib.config import ROOT_DIR, get_project_paths, load_storyboard
from lib.validation import StoryboardValidationError, validate_storyboard


def test_storyboard_validates_cleanly() -> None:
    sb = load_storyboard()
    warnings = validate_storyboard(sb)
    assert isinstance(warnings, list)
    assert len(sb["shots"]) == 9
    assert sb["config"]["shot_9_address_variant"] == "neutral"


def test_secondary_storyboard_validates_and_isolates_paths() -> None:
    sb1_path = ROOT_DIR / "storyboard-1.json"
    sb1 = load_storyboard(sb1_path)
    validate_storyboard(sb1)
    assert sb1["config"]["narrator_voice"] == "male"
    assert sb1["config"]["use_character_reference"] is False

    default_paths = get_project_paths()
    sb1_paths = get_project_paths(sb1_path, title=sb1["title"])
    assert default_paths.slug == "default"
    assert sb1_paths.slug == "storyboard-1"
    assert sb1_paths.keyframes_dir != default_paths.keyframes_dir
    assert sb1_paths.vertical_dir != default_paths.vertical_dir
    assert sb1_paths.cache_dir != default_paths.cache_dir


def test_duplicate_shot_id_fails() -> None:
    sb = copy.deepcopy(load_storyboard())
    sb["shots"][1]["id"] = 1
    with pytest.raises(StoryboardValidationError, match="Duplicate"):
        validate_storyboard(sb)


def test_invalid_shot_order_fails() -> None:
    sb = copy.deepcopy(load_storyboard())
    sb["shots"][0]["id"], sb["shots"][1]["id"] = 2, 1
    with pytest.raises(StoryboardValidationError, match="ordered 1..9"):
        validate_storyboard(sb)


def test_missing_narration_fails() -> None:
    sb = copy.deepcopy(load_storyboard())
    sb["shots"][3]["narration_am"] = "   "
    with pytest.raises(StoryboardValidationError, match="empty Amharic narration"):
        validate_storyboard(sb)


def test_invalid_address_variant_fails() -> None:
    sb = copy.deepcopy(load_storyboard())
    sb["config"]["shot_9_address_variant"] = "invalid"
    with pytest.raises(StoryboardValidationError):
        validate_storyboard(sb)
