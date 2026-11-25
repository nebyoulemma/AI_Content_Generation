# A Mother's Journey — The Heritage Short

A reproducible, modular AI film-generation pipeline that transforms a validated `storyboard.json` into a complete, watchable 60–90 second short film (*A Mother's Journey*) narrated in Amharic with English subtitles, consistent character direction, original Ethiopian-pentatonic instrumental music, and vertical/horizontal exports.

## Film Concept

*A Mother's Journey* follows a fictional Ethiopian mother through an ordinary day in Addis Ababa—from quiet morning preparation to navigating the midday city and returning home at dusk—centering on quiet maternal strength and her promise to her unborn child.

## Features

- **Storyboard as Source of Truth:** JSON Schema-validated `storyboard.json` (`schema/storyboard.schema.json`).
- **Hard 60–90s Runtime Enforcement:** Measures every generated Amharic narration WAV via `ffprobe`, computes visual padding, and fails assembly if outside `[60, 90]` seconds.
- **Content-Hash Caching:** Per-stage, per-shot SHA-256 caching (`cache/`). Editing one shot's prompt or narration regenerates only affected downstream assets.
- **Provider Abstraction & Fallbacks:** Gemini (text + TTS), Cloudflare Workers AI (FLUX images), FFmpeg Ken Burns motion (default/fallback), optional Kaggle Wan 2.2 / ACE-Step upgrades, and procedural Ethiopian-pentatonic instrumental music fallback.
- **Broadcast-Style Assembly:** Sidechain music ducking (`sidechaincompress`), two-pass `-14 LUFS` / `-1 dBTP` loudness normalization (`loudnorm`), burned-in English subtitles, 3-second `"Made with AI"` end card, and both 9:16 vertical (`1080x1920`) and 16:9 horizontal (`1920x1080` blurred-background pillarbox) exports.

## Prerequisites (Windows)

- Python 3.11+ (managed via `uv`)
- `uv` package manager
- `ffmpeg` and `ffprobe` (automatically installed into `.tools/ffmpeg/bin/` if not on PATH)
- Git

## Setup & Configuration

1. Install Python dependencies:
   ```powershell
   uv sync --group dev
   ```
2. Fill in your API credentials in `.env` (copied from `.env.example`):
   - `GEMINI_API_KEY` — Google AI Studio API key (free tier)
   - `CF_ACCOUNT_ID` — Cloudflare Account ID
   - `CF_API_TOKEN` — Cloudflare Workers AI API token
   - `HF_TOKEN` — Optional (not required)
3. Validate the environment and run smoke tests:
   ```powershell
   .\scripts\heritage.ps1 validate
   .\scripts\heritage.ps1 smoke-test
   ```

## Running the Pipeline

On Windows PowerShell (or via `Makefile` if `make` is installed):

```powershell
# Generate the complete film end-to-end (uses cache where valid)
.\scripts\heritage.ps1 film

# Individual stages
.\scripts\heritage.ps1 narration
.\scripts\heritage.ps1 radio-cut
.\scripts\heritage.ps1 keyframes
.\scripts\heritage.ps1 shots
.\scripts\heritage.ps1 music
.\scripts\heritage.ps1 report

# Regenerate a single shot (e.g., Shot 4)
.\scripts\heritage.ps1 shot -Shot 4

# Run automated tests
.\scripts\heritage.ps1 test
```

## Output Locations

- **Vertical Master (9:16):** `outputs/vertical/a_mothers_journey_vertical.mp4`
- **Horizontal Export (16:9):** `outputs/horizontal/a_mothers_journey_horizontal.mp4`
- **Radio Cut Prototype:** `outputs/previews/radio_cut.mp4`
- **Validation & Timing Reports:** `reports/timing-report.json`, `reports/export-validation.json`, `reports/pipeline-summary.json`
- **Telemetry Log:** `runs.jsonl`
