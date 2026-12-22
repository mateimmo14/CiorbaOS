# polonic-4-icons (Task 4: XFCE app icons in artwork/appicons.py)

## Status
DONE, not committed (no git writes by this agent except the handoff push script).

## Done
- Icon= names verified from the .debs (Ubuntu noble / universe, data only, never run):
  - thunar org.xfce.thunar; xfce4-terminal org.xfce.terminal; mousepad org.xfce.mousepad; ristretto org.xfce.ristretto
  - xfce4-taskmanager org.xfce.taskmanager; xfce4-screenshooter org.xfce.screenshooter
  - xfce-settings-manager org.xfce.settings.manager; galculator galculator; mpv mpv; blueman-manager blueman
  - pavucontrol multimedia-volume-control; xfce4-clipman (app) xfce4-clipman-plugin; xfce4-appfinder org.xfce.appfinder
- New glyphs drawn (same tile style): screenshot (Poză la oală), tray (Tava, cloche on platter), volume (Volum, speaker), bluetooth (rune + tomato dot).
- Aliases added to APP_ICONS: org.xfce.thunar, org.xfce.terminal, org.xfce.mousepad, org.xfce.ristretto, org.xfce.taskmanager, org.xfce.screenshooter, org.xfce.settings.manager, xfce4-clipman-plugin, galculator, mpv, blueman, multimedia-volume-control.
- sheet_svg() added (contact_sheet now uses it). tests/appicons-test.py added: passes (37 icons).
- app-grid-test.py still passes.
- Renders: scratchpad/icons/render/full.svg.png, new/*.png at 512, 64, 32.

## Not done / decisions
- org.xfce.appfinder NOT aliased: no existing glyph fits; not in the design's name list.

## Files touched
- artwork/appicons.py, tests/appicons-test.py (new)

## Untested
- Real rendering in the Ciorba theme on a booted XFCE/Bors system (CI only).
- Sheet PNG via qlmanage (not rsvg); qlmanage crops tall sheets, so the full sheet was rendered in one 6-column grid and the last row cut off; the last icon (tray) was checked separately.
