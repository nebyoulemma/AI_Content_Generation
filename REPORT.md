# Assignment Report — AI Content Generation: The Heritage Short

## 1. Project Overview & Creative Intent

*A Mother's Journey* is a 63.42-second AI-generated short film following a fictional Ethiopian mother through an ordinary day in Addis Ababa, narrated in Amharic with burned-in English subtitles. Built as a reproducible, schema-driven Python + FFmpeg pipeline, the entire film can be regenerated from [storyboard.json](storyboard.json) with a single command (`.\scripts\heritage.ps1 film`).

## 2. Technical Architecture & Pipeline Implementation

- **Storyboard Contract:** [storyboard.json](storyboard.json) validated against [schema/storyboard.schema.json](schema/storyboard.schema.json) (`12/12` pytest unit tests passing).
- **Content-Hash Caching:** Per-stage, per-shot SHA-256 manifests in `cache/` (`CACHED` vs `GENERATED` vs `FALLBACK`).
- **Narration & Timing:** Amharic TTS via `gemini-2.5-flash-preview-tts` (Shots 1–8) and `gemini-3.8-flash-tts` (Shot 9) using voice `Aoede`. Total narration = `53.68s`; total shots = `60.43s`; `"Made with AI"` end card = `3.0s`; total exported film = **`63.42s`** (strictly within `60–90s`).
- **Visuals & Motion:** 4 character reference candidates + 9 keyframes via Cloudflare Workers AI `@cf/black-forest-labs/flux-2-klein-4b` with `input_image_0` reference conditioning, animated via FFmpeg Ken Burns (`zoompan`).
- **Music & Assembly:** 3 original Ethiopian-pentatonic instrumental candidates (`tizita_warm_strings` selected), mixed with `sidechaincompress` ducking and two-pass `loudnorm` (`-14.05 LUFS`, `-1.0 dBTP`), exported in 9:16 vertical (`1080x1920`) and 16:9 horizontal (`1920x1080` blurred-background pillarbox).

## 3. Documentation & Evidence

- **Architecture:** [ARCHITECTURE.md](ARCHITECTURE.md)
- **Creative Design:** [DESIGN.md](DESIGN.md)
- **Experiments:** [EXPERIMENTS.md](EXPERIMENTS.md)
- **Failures & Recovery:** [FAILURES.md](FAILURES.md)
- **Cost & Quota Analysis:** [COSTS.md](COSTS.md)
- **Ethics & Provenance:** [ETHICS.md](ETHICS.md)
- **Telemetry & Validation Reports:** [runs.jsonl](runs.jsonl), [reports/timing-report.json](reports/timing-report.json), [reports/export-validation.json](reports/export-validation.json), [reports/pipeline-summary.json](reports/pipeline-summary.json)
- **Audience Testing:** [reports/test-1-results.md](reports/test-1-results.md) and [reports/test-2-results.md](reports/test-2-results.md) — **Pending** real participant feedback collection.
- **Walkthrough & Public Post:** [reports/walkthrough.md](reports/walkthrough.md) and [reports/public-post.md](reports/public-post.md)
