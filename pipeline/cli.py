"""Command-line interface for The Heritage Short production pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lib.caching import CacheManager
from lib.config import ensure_project_dirs, get_project_paths, load_storyboard
from lib.logging import get_logger
from pipeline.assemble import run_assemble
from pipeline.keyframes import run_keyframes
from pipeline.music import run_music
from pipeline.narration import build_radio_cut, compare_voices_on_shot_1, run_narration
from pipeline.report import run_report
from pipeline.shots import run_shots
from pipeline.smoke_test import run_smoke_test
from pipeline.timing import run_timing
from pipeline.validate import run_validate

logger = get_logger()


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="heritage",
        description="A Mother's Journey — Reproducible AI Film Generation Pipeline",
    )
    parser.add_argument(
        "command",
        choices=[
            "setup",
            "validate",
            "smoke-test",
            "compare-voices",
            "narration",
            "radio-cut",
            "keyframes",
            "shots",
            "music",
            "film",
            "report",
            "clean-cache",
        ],
        help="Pipeline command to run",
    )
    parser.add_argument("--storyboard", type=Path, default=None, help="Path to storyboard JSON (default: storyboard.json)")
    parser.add_argument("--shot", type=int, default=None, help="Target a single shot ID (1..9)")
    parser.add_argument("--force", action="store_true", help="Bypass content-hash cache")
    parser.add_argument("--draft", action="store_true", help="Render lower-resolution draft shots")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    sb_path: Path | None = args.storyboard

    try:
        if args.command == "setup":
            ensure_project_dirs()
            res = run_validate(storyboard_path=sb_path)
            print(json.dumps(res, indent=2))
        elif args.command == "validate":
            res = run_validate(storyboard_path=sb_path)
            print(json.dumps(res, indent=2))
        elif args.command == "smoke-test":
            res = run_smoke_test()
            print(json.dumps(res, indent=2))
        elif args.command == "compare-voices":
            res = compare_voices_on_shot_1(force=args.force, storyboard_path=sb_path)
            print(json.dumps(res, indent=2))
        elif args.command == "narration":
            run_narration(storyboard_path=sb_path, shot_filter=args.shot, force=args.force)
            if args.shot is None:
                run_timing(storyboard_path=sb_path)
        elif args.command == "radio-cut":
            run_narration(storyboard_path=sb_path, shot_filter=args.shot, force=args.force)
            out = build_radio_cut(storyboard_path=sb_path)
            print(f"Radio cut ready: {out}")
        elif args.command == "keyframes":
            run_keyframes(storyboard_path=sb_path, shot_filter=args.shot, force=args.force)
        elif args.command == "shots":
            run_shots(storyboard_path=sb_path, shot_filter=args.shot, force=args.force, draft=args.draft)
        elif args.command == "music":
            out = run_music(storyboard_path=sb_path, force=args.force)
            print(f"Music score ready: {out}")
        elif args.command == "film":
            run_validate(storyboard_path=sb_path)
            run_narration(storyboard_path=sb_path, shot_filter=args.shot, force=args.force)
            run_timing(storyboard_path=sb_path)
            run_keyframes(storyboard_path=sb_path, shot_filter=args.shot, force=args.force)
            run_shots(storyboard_path=sb_path, shot_filter=args.shot, force=args.force, draft=args.draft)
            run_music(storyboard_path=sb_path, force=args.force)
            res = run_assemble(storyboard_path=sb_path)
            run_report(storyboard_path=sb_path)
            print(json.dumps(res, indent=2))
        elif args.command == "report":
            res = run_report(storyboard_path=sb_path)
            print(json.dumps(res, indent=2))
        elif args.command == "clean-cache":
            sb = load_storyboard(sb_path)
            paths = get_project_paths(sb_path, title=sb["title"])
            removed = CacheManager(cache_dir=paths.cache_dir).clear()
            print(f"Removed {removed} cache manifest(s).")
        return 0
    except Exception as exc:
        logger.error("Command '%s' failed: %s", args.command, exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
