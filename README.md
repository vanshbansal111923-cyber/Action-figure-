# Style A: Action-Figure PBR (Zero-Slop Code-Built 3D Short)

- **Specs**: `720x1280` (9:16), `24 fps`, `1,778 frames` (`74.06s`), **25 shots**, **ZERO on-screen text or captions**.
- **Peak-Detailing Stack**: Procedural PBR micro-detail + AO edge-wear + Clearcoat, soft Area Light 3-point + Rim lighting, procedural Cosmic HDRI, planar-reflective tiled floors, 3-layer particles, AgX Fog Glow bloom + vignette, and pure-Python synthesized SFX mixed with `vo.mp3`.

## Option 1: Google Colab (T4 GPU — Recommended, ~15–25 min total)
1. Open `render_colab_t4.ipynb` in Google Colab and select **Runtime → Change runtime type → T4 GPU**.
2. Run Cells 1–4 to verify the GPU and inspect the **6 key preview frames + 3-second motion test** (~1–2 min).
3. Run Cell 5 to render all 1,778 frames with **auto-resume PNG checkpointing directly into Google Drive** and export `final_style_A_short.mp4`.

## Option 2: GitHub Actions (20 Parallel Runners — Unattended)
1. Push the unzipped folder to a **public** GitHub repository (public repos get unlimited free Actions minutes, max 20 concurrent runners on Free tier).
2. Open the **Actions** tab → **Render 3D Short (Style A)** → **Run workflow**.
3. Run `mode: preview` first (~2 min) to approve the 6 test frames, then run `mode: full` to render across 20 parallel runners and download `final_style_A_mp4` from Artifacts.
