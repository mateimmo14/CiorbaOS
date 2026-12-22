# Wallpapers: perisoare v2 import

Status: DONE. Importer run, tests, previews, crops and visual review finished. Nothing committed (handoff rule: no git write in the main repo).

Done:
- Sources decode fully, 5332x3000, opaque (alpha 255). Dark source re-saved 15:06, light 15:05.
- prepare_assets.py --release-dark/--release-light --release perisoare ran (exit 0), no --allow-upscale.
- Outputs: assets/wallpaper-perisoare-dark.webp 5328x2997 RGB, 1361070 bytes; light 5328x2997 RGB, 1034908 bytes. Both under 6 MB.
- tests/wallpaper-test.py (venv python, -I): exit 0.
- Previews (1600x900) and four 1600x900 crops written to the scratchpad wpimport folder.
- Visual review: sharpness moderate and soft at 100% (AI-upscale look, smeared wood grain on dark). Borders crisp on both. Light border covers the spoon tip (about 80 px of the handle end at full size hidden under the border). Dark spoon tip clears the border by about 10 px.

Next: none for this agent. Owner decision needed on the light spoon overlap.

Files:
- assets/wallpaper-perisoare-dark.webp, assets/wallpaper-perisoare-light.webp (only these were written)
- scratchpad wpimport: preview-dark.png, preview-light.png, crop-dark-bowl.png, crop-dark-spoon.png, crop-light-bowl.png, crop-light-spoon.png, tip-light-check.png

Open problems:
- Light: border hides the spoon tip (see above).
- Dark: byte size of the output is identical to the earlier import; source was re-saved after that import. Likely same pixels; the old file was overwritten, so not compared.
- Observed, not mine: 0-byte perisoare/lamaie .webp files appeared in the Documents wallpaper folder at 15:08; left untouched.
