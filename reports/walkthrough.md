# 5-Minute Walkthrough Script — A Mother's Journey

**Target Runtime:** <= 5:00 minutes

1. **[0:00–0:45] The Final Film:** Play `outputs/vertical/a_mothers_journey_vertical.mp4` (and show `outputs/horizontal/a_mothers_journey_horizontal.mp4`).
2. **[0:45–1:30] Architecture & Storyboard as Source of Truth:** Show `storyboard.json`, `schema/storyboard.schema.json`, and `ARCHITECTURE.md`.
3. **[1:30–2:15] Pipeline Command:** Run `.\scripts\heritage.ps1 film` (all 9 shots report `CACHED`).
4. **[2:15–3:30] Cache Invalidation Demo:** Edit Shot 4's `image_prompt` in `storyboard.json`, re-run `.\scripts\heritage.ps1 film`, and demonstrate that Shots 1–3, 5–9, narration, and music remain `CACHED` while only Shot 4 keyframe, Shot 4 motion, and final assembly regenerate.
5. **[3:30–4:15] Telemetry, Experiments & Failures:** Show `runs.jsonl`, `EXPERIMENTS.md`, and `FAILURES.md`.
6. **[4:15–5:00] Runtime & Export Validation:** Show `reports/timing-report.json` and `reports/export-validation.json` confirming `60s <= duration <= 90s`, `-14 LUFS`, subtitles, and `"Made with AI"` end card.
