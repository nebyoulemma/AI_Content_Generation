# Creative & Production Design — A Mother's Journey

## Target Audience

Ethiopian viewers and members of the Ethiopian diaspora, particularly people who appreciate stories about family, motherhood, everyday life, and cultural identity. The film is designed to feel intimate, sincere, warm, and emotionally relatable—not like a commercial, a music video, or an exaggerated AI showcase.

## Creative Intent & Emotional Objective

Follow a fictional Ethiopian mother through an ordinary day in Addis Ababa—morning preparation, afternoon hustle, and evening return—highlighting the quiet strength of motherhood, small everyday sacrifices, and the intimate promise she makes to her unborn child.

## Character Design

- Fictional Ethiopian woman in her late twenties, visibly pregnant in her third trimester.
- Warm brown skin, simple braided hairstyle, white cotton *netela* shawl with a colourful woven border over simple everyday clothing.
- Natural, understated appearance with calm, thoughtful expression.

## Visual Direction

Every keyframe prompt appends the shared style block:
> *"Warm natural light, soft film grain, muted earthy palette with warm ochre and terracotta accents, shallow depth of field, intimate documentary feel, Addis Ababa, photorealistic."*

- Vertical-native (`9:16`) composition with centered framing so a `16:9` horizontal version can be produced cleanly via blurred-background pillarbox without cropping key subjects.
- Low-face and tactile close-up compositions (Shots 1, 5, 6) are intentionally used to reduce facial identity drift.

## Narration & Subtitle Design

- **Language:** Spoken Amharic (`gemini-2.5-flash-preview-tts`) with English burned-in subtitles.
- **Shot 9 Address Variant:** Configurable (`male`, `female`, `neutral`), defaulting to `neutral` (`ልጄ ሆይ`).
- **Subtitles:** Maximum 2 lines, ~40 characters per line, positioned in the vertical safe area (`MarginV=140`), strictly ending before the 3-second `"Made with AI"` end card.

## Music Direction

Original Ethiopian-pentatonic instrumental score (warm acoustic texture, sparse arrangement, no vocals, gradual emotional swell toward Shot 9), ducked under narration via `sidechaincompress`.

## Audience Testing

- **Test 1 (Radio Cut):** [reports/test-1-results.md](reports/test-1-results.md) — **REAL PARTICIPANT TESTING.** Preliminary review (`P1`–`P3`) highlights conversational Amharic phrasing, tighter middle pacing, clearer afternoon-to-evening transition, and preserving the final emotional pause.
- **Test 2 (Film):** [reports/test-2-results.md](reports/test-2-results.md) — **REAL PARTICIPANT TESTING.** Preliminary review (`P4`–`P6`) highlights overall story clarity, intimate documentary feel, and memorable final scene, alongside proposed checks for cross-shot character consistency, mobile subtitle safe-area placement, and smoother transitions.
