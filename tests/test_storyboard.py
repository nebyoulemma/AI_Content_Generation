"""Tests for storyboard.json schema and semantic validation."""

from __future__ import annotations

import copy

import pytest

from lib.config import load_storyboard
from lib.validation import StoryboardValidationError, validate_storyboard


def test_storyboard_validates_cleanly() -> None:
    sb = load_storyboard()
    warnings = validate_storyboard(sb)
    assert isinstance(warnings, list)
    assert len(sb["shots"]) == 9
    assert sb["config"]["shot_9_address_variant"] == "neutral"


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
