# Experiment Log — The Heritage Short

All experiments below reflect actual executions and measured results from this build.

## 1. Gemini TTS Voice Comparison on Shot 1 (`Aoede` vs `Kore` vs `Leda`)

- **Hypothesis:** `Aoede` will deliver a calm, warm, unhurried motherly pacing in Amharic without rushing.
- **What changed:** Voice name (`Aoede`, `Kore`, `Leda`).
- **What stayed constant:** Shot 1 Amharic text, `gemini-2.5-flash-preview-tts`, style instruction.
- **Actual result:** `Aoede` = `5.651s`, `Kore` = `5.811s`, `Leda` = `5.011s`.
- **Decision:** Selected `Aoede` across all shots for consistent, unhurried warmth.

## 2. Original Amharic Narration Timing vs 60–90s Budget

- **Hypothesis:** The initial Amharic script with natural `0.75s` visual padding per shot and a `3.0s` end card will fit comfortably within `60–90s` without accelerating audio (> 1.0x).
- **Actual result:** Measured narration total = `53.68s` (Shot 1: `5.57s`, Shot 2: `6.13s`, Shot 3: `6.85s`, Shot 4: `6.81s`, Shot 5: `6.53s`, Shot 6: `6.57s`, Shot 7: `6.13s`, Shot 8: `3.81s`, Shot 9: `5.28s`). With `0.75s` padding/shot (`60.43s` shots) + `3.0s` end card = **`63.43s`** (`63.42s` measured on final MP4).
- **Decision:** Kept the original Amharic lines at 1.00x speed (no acceleration needed) and passed the 60–90s hard gate.

## 3. `flux-2-klein-4b` Reference-Image Conditioning (`input_image_0`)

- **Hypothesis:** Passing `approved_reference.png` via `input_image_0` to `@cf/black-forest-labs/flux-2-klein-4b` preserves character identity across all 9 shots.
- **Actual result:** Facial features, braided hair, netela shawl, and pregnancy silhouette remained nearly identical across all 9 shots, while background and lighting adapted to each shot's prompt (e.g., busy market in Shot 4, fresh fruit stall in Shot 5, warm evening light in Shot 9). Tradeoff: `input_image_0` also preserved the reference pose strongly across shots.
- **Decision:** Kept `flux-2-klein-4b` with `input_image_0` for maximum character consistency.

## 4. Three Procedural Ethiopian-Pentatonic Music Candidates

- **Hypothesis:** A sparse D-major Tizita pentatonic arrangement (`candidate_1.wav`) will sit gently under Amharic narration without melodic distraction.
- **Actual result:** Generated `candidate_1` (`tizita_warm_strings`), `candidate_2` (`ambassel_reflective_harp`), and `candidate_3` (`anchihoye_dawn_pad`). Selected `candidate_1` (`tizita_warm_strings`) for its warm acoustic character and smooth emotional swell.

## 5. Audio Ducking & Two-Pass Loudness Normalization

- **Parameters:** `sidechaincompress` (`threshold=0.02, ratio=6, attack=300ms, release=1500ms`) + 2-pass `loudnorm` (`I=-14, TP=-1`).
- **Actual result:** Final exports measured **`-14.05 LUFS`** integrated loudness and **`-1.0 dBTP`** true peak.

## 6. Vertical-to-Horizontal Pillarbox Export

- **Method:** `1920x1080` blurred-background pillarbox (`boxblur=25:5`) preserving the full `1080x1920` vertical frame and burned-in subtitles without cropping.
- **Actual result:** Both `1080x1920` and `1920x1080` exports validated cleanly at `63.42s`.
