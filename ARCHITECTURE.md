# System Architecture — The Heritage Short

## Overview

The pipeline is a modular Python application driven by `storyboard.json` as the single source of truth. Every stage is decoupled from external providers via `providers/` and guarded by SHA-256 content-hash caching (`lib/caching.py`).

```mermaid
flowchart TD
    SB["storyboard.json + schema/storyboard.schema.json"] --> VAL["Stage 1: Validate"]
    VAL --> NAR["Stage 2: Amharic TTS Narration (Gemini)"]
    NAR --> TIM["Timing Budget (60-90s Hard Check)"]
    TIM --> SUB["Stage 8: English Subtitles (ASS/SRT)"]
    TIM --> RAD["Radio Cut Prototype"]
    VAL --> CHAR["Stage 3: Character Reference (Cloudflare)"]
    CHAR --> KF["Stage 4: 9 Keyframes (Cloudflare)"]
    KF --> MOT["Stage 5/6: Motion (Wan 2.2 if valid else FFmpeg Ken Burns)"]
    VAL --> MUS["Stage 7: Instrumental Music (ACE-Step or Procedural Pentatonic)"]
    MOT --> ASM["Stage 9/10: FFmpeg Assembly + Ducking + 2-Pass Loudnorm"]
    SUB --> ASM
    MUS --> ASM
    TIM --> ASM
    ASM --> VERT["outputs/vertical/ (9:16)"]
    ASM --> HORIZ["outputs/horizontal/ (16:9)"]
    VERT --> PROBE["ffprobe Export Validation"]
    HORIZ --> PROBE
```

## Key Engineering Guarantees

1. **Storyboard Contract (`lib/validation.py`):** Validates JSON Schema + unique ordered IDs `1..9`, non-empty prompts/narration/subtitles, valid address variant, and runtime bounds `[60, 90]`.
2. **Content-Hash Caching (`lib/caching.py`):** Each stage/shot computes a SHA-256 over its exact inputs (prompt, narration, model ID, seed, upstream file hashes). Unchanged shots report `CACHED`; modified shots invalidate only themselves and downstream dependents.
3. **Retry & Error Classification (`lib/retry.py`):** Permanent auth/model errors (`401`, `403`, `404`) fail fast; transient rate/network errors (`429`, `5xx`, timeouts) retry up to 3 times with exponential backoff.
4. **Telemetry (`lib/logging.py`):** Every model/media call appends a structured JSON line to `runs.jsonl` with secret redaction.
5. **Runtime Validation:** Final assembly fails if `ffprobe` reports total duration `< 60s` or `> 90s`, or if video/audio streams, subtitles, or the end card are missing.
