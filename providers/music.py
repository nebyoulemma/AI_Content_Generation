"""Original instrumental music provider (ACE-Step Kaggle or procedural Ethiopian pentatonic fallback)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from lib.media import run_ffmpeg

# Ethiopian Tizita Major pentatonic frequencies (C4=261.63, D4=293.66, E4=329.63, G4=392.00, A4=440.00)
# Transpose to warm D major / F major register for intimate acoustic warmth
CANDIDATE_SCALES = {
    1: {
        "name": "tizita_warm_strings",
        "root": 146.83,  # D3
        "notes": [293.66, 329.63, 369.99, 440.00, 493.88, 587.33],  # D E F# A B D5
        "tempo_sec": 1.6,
        "brightness": 0.35,
    },
    2: {
        "name": "ambassel_reflective_harp",
        "root": 130.81,  # C3
        "notes": [261.63, 277.18, 349.23, 392.00, 415.30, 523.25],  # C Db F G Ab C5
        "tempo_sec": 1.85,
        "brightness": 0.28,
    },
    3: {
        "name": "anchihoye_dawn_pad",
        "root": 174.61,  # F3
        "notes": [261.63, 293.66, 349.23, 392.00, 440.00, 523.25],  # F G A C D (F-centered)
        "tempo_sec": 1.5,
        "brightness": 0.32,
    },
}


def generate_procedural_candidate(
    output_path: Path,
    *,
    candidate_index: int = 1,
    duration_seconds: float = 92.0,
    sample_rate: int = 44100,
) -> Path:
    """Synthesize a warm, sparse, original Ethiopian-pentatonic instrumental score."""
    cfg = CANDIDATE_SCALES.get(candidate_index, CANDIDATE_SCALES[1])
    notes: list[float] = cfg["notes"]  # type: ignore[assignment]
    root: float = cfg["root"]  # type: ignore[assignment]
    step_sec: float = cfg["tempo_sec"]  # type: ignore[assignment]
    brightness: float = cfg["brightness"]  # type: ignore[assignment]

    raw_wav = output_path.with_suffix(".raw.wav")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_samples = int(duration_seconds * sample_rate)
    # Deterministic sparse arpeggio pattern
    pattern = [0, 2, 3, 4, 2, 1, 3, 5, 4, 3, 2, 0]

    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)

        chunk_size = 4410  # 0.1s chunks for fast synthesis
        buf = bytearray()
        for start_idx in range(0, total_samples, chunk_size):
            end_idx = min(start_idx + chunk_size, total_samples)
            for i in range(start_idx, end_idx):
                t = i / sample_rate
                # Global emotional arc: gentle fade in (3s), swell toward 65-80s, fade out at end
                fade_in = min(1.0, t / 3.0)
                fade_out = min(1.0, max(0.0, (duration_seconds - t) / 4.0))
                emotional_swell = 0.65 + 0.35 * math.sin(min(1.0, t / duration_seconds) * math.pi * 0.85)

                # Warm low drone pad (root + fifth)
                pad = (
                    0.28 * math.sin(2.0 * math.pi * root * t)
                    + 0.14 * math.sin(2.0 * math.pi * (root * 1.5) * t)
                    + 0.08 * math.sin(2.0 * math.pi * (root * 2.0) * t)
                )

                # Sparse plucked acoustic note
                step_idx = int(t / step_sec)
                local_t = t - (step_idx * step_sec)
                note_freq = notes[pattern[step_idx % len(pattern)]]
                pluck_env = math.exp(-2.6 * local_t) * min(1.0, local_t / 0.03)
                pluck = (
                    0.35 * math.sin(2.0 * math.pi * note_freq * t)
                    + brightness * 0.15 * math.sin(2.0 * math.pi * note_freq * 2.0 * t)
                ) * pluck_env

                sample_val = (pad + pluck) * fade_in * fade_out * emotional_swell * 0.45
                clamped = max(-0.98, min(0.98, sample_val))
                buf.extend(struct.pack("<h", int(clamped * 32767)))

            wf.writeframes(bytes(buf))
            buf.clear()

    # Apply gentle stereo widening and warm low-pass filter via FFmpeg
    run_ffmpeg(
        [
            "-i",
            str(raw_wav),
            "-af",
            "lowpass=f=3200,aecho=0.8:0.88:60:0.25,pan=stereo|c0=c0|c1=c0",
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            str(output_path),
        ]
    )
    raw_wav.unlink(missing_ok=True)
    return output_path
