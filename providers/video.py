"""Video motion provider: prefers optional Wan 2.2 clip if present, else FFmpeg Ken Burns."""

from __future__ import annotations

from pathlib import Path

from lib.media import get_media_info, run_ffmpeg

# Gentle cinematic motion presets (no fast zooms, no jarring pans)
KEN_BURNS_PRESETS = {
    "slow_zoom_in": "zoompan=z='min(zoom+0.0008,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}",
    "slow_zoom_out": "zoompan=z='if(lte(zoom,1.0),1.12,max(1.0,zoom-0.0008))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}",
    "pan_right_gentle": "zoompan=z='1.08':d={frames}:x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}",
    "pan_left_gentle": "zoompan=z='1.08':d={frames}:x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}",
    "pan_up_subtle": "zoompan=z='1.08':d={frames}:x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{frames})':s={w}x{h}:fps={fps}",
    "pan_down_subtle": "zoompan=z='1.08':d={frames}:x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*on/{frames}':s={w}x{h}:fps={fps}",
}


def render_ken_burns_shot(
    image_path: Path,
    output_path: Path,
    *,
    duration_seconds: float,
    preset: str = "slow_zoom_in",
    width: int = 1080,
    height: int = 1920,
    fps: int = 24,
) -> Path:
    """Render a still keyframe into a smooth H.264 moving shot using FFmpeg zoompan."""
    if not image_path.exists():
        raise FileNotFoundError(f"Keyframe image not found: {image_path}")

    frames = max(int(round(duration_seconds * fps)), fps)
    expr_template = KEN_BURNS_PRESETS.get(preset, KEN_BURNS_PRESETS["slow_zoom_in"])
    # Upscale source slightly before zoompan to keep subpixel motion crisp
    scale_filter = f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,crop={width * 2}:{height * 2}"
    zoompan_filter = expr_template.format(frames=frames, w=width, h=height, fps=fps)
    vf = f"{scale_filter},{zoompan_filter},setsar=1,format=yuv420p"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-vf",
            vf,
            "-t",
            f"{duration_seconds:.3f}",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(output_path),
        ]
    )
    return output_path


def validate_wan_clip(clip_path: Path, min_duration: float = 2.0) -> bool:
    """Return True if an optional Wan 2.2 clip exists and is valid."""
    if not clip_path.exists() or clip_path.stat().st_size == 0:
        return False
    try:
        info = get_media_info(clip_path)
        return info.has_video and info.duration_seconds >= min_duration
    except Exception:
        return False
