# Cost & Quota Analysis

All stages ran on **free-tier** or **local open-source** resources with zero paid billing or payment cards.

| Stage | Provider | Model / Tool | Billing Tier | Logged Calls | Observed Limits & Notes | Estimated List-Price Equivalent |
|---|---|---|---|---|---|---|
| Smoke Test | Gemini & Cloudflare | `gemini-2.5-flash` / Workers AI | Free Tier | 2 | Verified connectivity & model lists | \$0 (Free Tier) |
| Voice Comparison | Google AI Studio | `gemini-2.5-flash-preview-tts` | Free Tier | 3 | 3 RPM / 10 RPD free-tier quota | \$0 (Free Tier) |
| Amharic Narration | Google AI Studio | `gemini-2.5-flash-preview-tts` (Shots 1–8) + `gemini-3.8-flash-tts` (Shot 9) | Free Tier | 10 (incl. 2 quota retries/failures) | Hit 10 RPD limit on `gemini-2.5-flash-tts` after Shot 8; completed Shot 9 via `gemini-3.8-flash-tts` | \$0 (Free Tier) |
| Character Ref (4) & Keyframes (9) | Cloudflare Workers AI | `@cf/black-forest-labs/flux-2-klein-4b` | Free Tier (Neurons) | 13 | All 13 images succeeded within daily free neuron quota (~11–22s each) | \$0 (Free Tier) |
| Moving Shots (9) | Local FFmpeg | `zoompan` Ken Burns | Local CPU | 9 | Deterministic local CPU rendering | \$0.00 |
| Instrumental Music (3) | Local Python + FFmpeg | Procedural Ethiopian Pentatonic | Local CPU | 3 | 100% local algorithmic synthesis | \$0.00 |
| Final Assembly & Exports | Local FFmpeg | H.264 / AAC / `sidechaincompress` / 2-pass `loudnorm` | Local CPU | 1 | Vertical (`1080x1920`) + Horizontal (`1920x1080`) | \$0.00 |

- **Total Logged Calls (`runs.jsonl`):** 41 (`25 GENERATED`, `12 FALLBACK`, `2 OK`, `2 FAILED` before recovery).
- **Total Measured Execution Latency:** `420.915s` (~7.0 minutes across all logged calls).
