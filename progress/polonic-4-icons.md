# polonic-4-icons (Task 4: XFCE app icon aliases in artwork/appicons.py)

## Status
In progress. Nothing edited in the repo yet.

## Done
- Read design section 6.4 and task 4. Existing glyphs in appicons.py: terminal, text_editor, files, image_viewer, video, archive, disks, tweaks, logs, settings, system_monitor, browser, calculator, doc_viewer, drivers, backups, gusturi, etc.
- Extracted the noble debs under scratchpad/debs/ and read the Icon= lines (source: Ubuntu noble .debs from archive.ubuntu.com).
  - thunar -> org.xfce.thunar; xfce4-terminal -> org.xfce.terminal; mousepad -> org.xfce.mousepad; ristretto -> org.xfce.ristretto
  - xfce4-taskmanager -> org.xfce.taskmanager; xfce4-screenshooter -> org.xfce.screenshooter
  - xfce4-settings: xfce-settings-manager -> org.xfce.settings.manager
  - galculator -> galculator; mpv -> mpv; blueman-manager -> blueman; pavucontrol -> multimedia-volume-control
- Design 6.4 names that look correct: all of the above.
- xfce4-clipman-plugin deb has no .desktop launcher (only libclipman.so). Clipman app icon still unknown.
- xfce4-appfinder is not in the partial main index in scratchpad/noble. Looking in universe index (archive.ubuntu.com dists/noble/universe/binary-amd64/Packages.gz, saved as scratchpad/icons/universe.gz). Pool directory listings return 403.

## Half-done
- Universe index download (done) and grep for clipman/appfinder packages (next).

## Next step
1. Find xfce4-clipman / xfce4-appfinder filenames in the universe index, download the debs into scratchpad/icons/, read their Icon= lines with bsdtar (data only, never run).
2. Add alias table to artwork/appicons.py (no duplicated drawing code); new glyphs only for screenshot, tray (clipman), volume if needed.
3. Write tests/appicons-test.py.
4. Render sheet with qlmanage/sips (no global installs); look at it at 512/64/32.

## Files touched
- none yet (planned: artwork/appicons.py, tests/appicons-test.py)

## Key facts
- Constraint: no commit, push, add, stash or checkout by this agent. Only the handoff push script may write to git.
- Pure-Python SVG; rsvg-convert is not installed on this Mac.

## Untested
- Everything: no render yet, no test yet.
