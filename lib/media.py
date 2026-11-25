"""FFmpeg and ffprobe media inspection and processing helpers."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class MediaInfo:
    """Measured properties of a media file from ffprobe."""

    path: Path
    duration_seconds: float
    width: int | None
    height: int | None
    fps: float | None
    video_codec: str | None
    audio_codec: str | None
    audio_sample_rate: int | None
    has_video: bool
    has_audio: bool


def find_executable(name: str) -> str:
    """Locate ffmpeg/ffprobe on PATH, project .tools/, imageio-ffmpeg, or common Windows locations."""
    project_root = Path(__file__).resolve().parent.parent
    local_bin = project_root / ".tools" / "ffmpeg" / "bin" / f"{name}.exe"
    if local_bin.exists():
        return str(local_bin)
    found = shutil.which(name)
    if found:
        return found
    candidates = [
        Path(f"C:/ProgramData/chocolatey/bin/{name}.exe"),
        Path(f"C:/ffmpeg/bin/{name}.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    if name == "ffmpeg":
        try:
            import imageio_ffmpeg

            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            pass
    raise FileNotFoundError(f"Required executable not found: {name}")


def run_ffmpeg(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run ffmpeg with the given arguments."""
    exe = find_executable("ffmpeg")
    return subprocess.run(
        [exe, "-y", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=check,
    )


def run_ffprobe(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run ffprobe with the given arguments."""
    exe = find_executable("ffprobe")
    return subprocess.run(
        [exe, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


def _probe_via_ffmpeg_stderr(path: Path) -> MediaInfo:
    """Fallback media inspection using `ffmpeg -i` when ffprobe binary is absent."""
    import re

    exe = find_executable("ffmpeg")
    proc = subprocess.run(
        [exe, "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    text = proc.stderr
    dur_m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    duration = 0.0
    if dur_m:
        h, m, s = float(dur_m.group(1)), float(dur_m.group(2)), float(dur_m.group(3))
        duration = round(h * 3600 + m * 60 + s, 4)

    vid_m = re.search(r"Video:\s*([^,\s]+).*?,\s*(\d+)x(\d+).*?(?:,\s*(\d+(?:\.\d+)?)\s*fps)?", text)
    has_video = bool(vid_m)
    video_codec = vid_m.group(1) if vid_m else None
    width = int(vid_m.group(2)) if vid_m else None
    height = int(vid_m.group(3)) if vid_m else None
    fps = float(vid_m.group(4)) if (vid_m and vid_m.group(4)) else None

    aud_m = re.search(r"Audio:\s*([^,\s]+).*?,\s*(\d+)\s*Hz", text)
    has_audio = bool(aud_m)
    audio_codec = aud_m.group(1) if aud_m else None
    audio_sample_rate = int(aud_m.group(2)) if aud_m else None

    return MediaInfo(
        path=path,
        duration_seconds=duration,
        width=width,
        height=height,
        fps=fps,
        video_codec=video_codec,
        audio_codec=audio_codec,
        audio_sample_rate=audio_sample_rate,
        has_video=has_video,
        has_audio=has_audio,
    )


def get_media_info(path: Path) -> MediaInfo:
    """Inspect a media file using ffprobe (or ffmpeg -i fallback if ffprobe is absent)."""
    if not path.exists():
        raise FileNotFoundError(f"Media file not found: {path}")

    try:
        proc = run_ffprobe(
            [
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ]
        )
    except FileNotFoundError:
        return _probe_via_ffmpeg_stderr(path)
    data = json.loads(proc.stdout)
    fmt = data.get("format", {})
    streams = data.get("streams", [])

    duration = float(fmt.get("duration") or 0.0)
    width = height = None
    fps = None
    video_codec = audio_codec = None
    audio_sample_rate = None
    has_video = has_audio = False

    for stream in streams:
        codec_type = stream.get("codec_type")
        if codec_type == "video" and not has_video:
            has_video = True
            width = stream.get("width")
            height = stream.get("height")
            video_codec = stream.get("codec_name")
            r_frame_rate = stream.get("r_frame_rate", "0/1")
            if "/" in r_frame_rate:
                num, den = r_frame_rate.split("/", 1)
                if float(den) > 0:
                    fps = round(float(num) / float(den), 3)
            if duration == 0.0 and stream.get("duration"):
                duration = float(stream["duration"])
        elif codec_type == "audio" and not has_audio:
            has_audio = True
            audio_codec = stream.get("codec_name")
            if stream.get("sample_rate"):
                audio_sample_rate = int(stream["sample_rate"])
            if duration == 0.0 and stream.get("duration"):
                duration = float(stream["duration"])

    return MediaInfo(
        path=path,
        duration_seconds=round(duration, 4),
        width=width,
        height=height,
        fps=fps,
        video_codec=video_codec,
        audio_codec=audio_codec,
        audio_sample_rate=audio_sample_rate,
        has_video=has_video,
        has_audio=has_audio,
    )


def measure_audio_duration(path: Path) -> float:
    """Measure exact duration of an audio file in seconds using ffprobe."""
    info = get_media_info(path)
    if not info.has_audio:
        raise ValueError(f"No audio stream found in {path}")
    return info.duration_seconds


def check_ffmpeg_capabilities() -> dict[str, Any]:
    """Verify FFmpeg supports required filters and codecs."""
    ffmpeg_exe = find_executable("ffmpeg")
    try:
        ffprobe_exe: str | None = find_executable("ffprobe")
    except FileNotFoundError:
        ffprobe_exe = None

    filters_proc = subprocess.run(
        [ffmpeg_exe, "-hide_banner", "-filters"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    encoders_proc = subprocess.run(
        [ffmpeg_exe, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    filters_out = filters_proc.stdout
    encoders_out = encoders_proc.stdout

    required_filters = ["zoompan", "subtitles", "ass", "sidechaincompress", "loudnorm"]
    required_encoders = ["libx264", "aac"]

    return {
        "ffmpeg_path": ffmpeg_exe,
        "ffprobe_path": ffprobe_exe,
        "filters": {f: (f in filters_out) for f in required_filters},
        "encoders": {e: (e in encoders_out) for e in required_encoders},
        "all_supported": all(f in filters_out for f in required_filters)
        and all(e in encoders_out for e in required_encoders),
    }


def convert_to_wav(
    input_path: Path,
    output_path: Path,
    *,
    sample_rate: int = 24000,
    channels: int = 1,
) -> Path:
    """Convert audio input to standard PCM WAV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-i",
            str(input_path),
            "-ar",
            str(sample_rate),
            "-ac",
            str(channels),
            "-c:a",
            "pcm_s16le",
            str(output_path),
        ]
    )
    return output_path
