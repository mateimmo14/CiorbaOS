# Wallpapers: perisoare v2 import

Status: importer run done; checks run; crops and previews written; visual review in progress.

Done:
- Sources decode fully, 5332x3000, opaque (alpha 255).
- prepare_assets.py --release-dark/--release-light --release perisoare ran (exit 0), no --allow-upscale.
- Outputs: assets/wallpaper-perisoare-dark.webp 5328x2997 RGB, 1329 KiB; light 5328x2997 RGB, 1011 KiB (1034908 bytes). Both well under 6 MB.
- tests/wallpaper-test.py (venv python, -I): exit 0, 4 checks ok.
- Previews 1600x900 and four 1600x900 crops written to the scratchpad wpimport folder.

Next:
- Read the six images and write the visual report (sharpness, AI artefacts, border, spoon coverage).

Files:
- assets/wallpaper-perisoare-dark.webp, assets/wallpaper-perisoare-light.webp (only these were written)
- scratchpad wpimport: preview-dark.png, preview-light.png, crop-{dark,light}-{bowl,spoon}.png

Open problems: none yet.
