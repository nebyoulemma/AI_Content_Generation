# Optional Kaggle GPU Upgrades (Wan 2.2 TI2V-5B & ACE-Step 1.5)

The core pipeline (`make film` / `.\scripts\heritage.ps1 film`) is **100% self-contained** and does **not** require Kaggle.

If you have Kaggle GPU quota available and want to upgrade selected shots (`1, 3, 4, 7, 9`) or generate an ACE-Step 1.5 score:

1. Authenticate Kaggle CLI locally:
   - Place your `kaggle.json` in `C:\Users\hp\.kaggle\kaggle.json` (never commit it).
   - Install optional Kaggle group: `uv sync --group kaggle`
2. Run `wan_runner.py` on a Kaggle GPU notebook (T4x2 or P100) using the exported keyframes from `assets/keyframes/shot_0X.png`.
3. Download each generated clip immediately as `assets/shots/wan_shot_0X.mp4`.
4. Re-run `.\scripts\heritage.ps1 film` — the assembler automatically prefers valid `wan_shot_0X.mp4` files and falls back to FFmpeg Ken Burns for all other shots.
