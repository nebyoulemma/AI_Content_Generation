"""Kaggle CLI inspection and optional GPU job helpers."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def is_kaggle_cli_available() -> bool:
    """Return True if the kaggle CLI executable is installed."""
    return shutil.which("kaggle") is not None


def is_kaggle_authenticated() -> bool:
    """Check if ~/.kaggle/kaggle.json exists or KAGGLE_USERNAME/KAGGLE_KEY are set."""
    import os

    cred_file = Path.home() / ".kaggle" / "kaggle.json"
    if cred_file.exists():
        return True
    return bool(os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))


def check_kaggle_status() -> dict[str, object]:
    """Inspect Kaggle CLI and authentication status without exposing credentials."""
    cli_ok = is_kaggle_cli_available()
    auth_ok = is_kaggle_authenticated()
    note = "Ready"
    if not cli_ok and not auth_ok:
        note = "Kaggle CLI not installed and ~/.kaggle/kaggle.json not found."
    elif not cli_ok:
        note = "Kaggle CLI not installed (optional: uv sync --group kaggle)."
    elif not auth_ok:
        note = "Kaggle CLI installed, but ~/.kaggle/kaggle.json is missing."
    return {
        "cli_available": cli_ok,
        "authenticated": auth_ok,
        "status": note,
    }


def list_kernels_dry_run() -> str:
    """Run a non-destructive kaggle kernels list check if authenticated."""
    if not (is_kaggle_cli_available() and is_kaggle_authenticated()):
        return "Kaggle unavailable or unauthenticated."
    proc = subprocess.run(
        ["kaggle", "kernels", "list", "--mine"],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout.strip() or proc.stderr.strip()
