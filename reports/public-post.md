# Draft Public Post (Do Not Publish Automatically)

I built an end-to-end, reproducible AI film-generation pipeline in Python and FFmpeg for **A Mother's Journey** (*The Heritage Short*)—a 60–90 second short film narrated in Amharic with English subtitles, following a fictional Ethiopian mother through an ordinary day in Addis Ababa.

### How the Pipeline Works
- **Storyboard as Source of Truth:** A JSON Schema-validated `storyboard.json` drives every stage.
- **Content-Hash Caching:** Editing one shot's prompt or narration regenerates only that shot and its downstream assembly, leaving all other assets cached.
- **Hard Runtime & Loudness Validation:** Every generated Amharic TTS clip is measured with `ffprobe` to guarantee the final film (including its 3-second *"Made with AI"* end card) stays strictly within 60–90 seconds and normalizes to `-14 LUFS`.
- **Resilient Fallbacks:** Uses FFmpeg Ken Burns motion and procedural Ethiopian-pentatonic instrumental synthesis as reliable defaults so the film completes without paid APIs or local GPUs.

*AI Disclosure: All visuals, narration, and pipeline-assisted assets in "A Mother's Journey" were generated with AI tools (Google Gemini, Cloudflare Workers AI, and FFmpeg).*
