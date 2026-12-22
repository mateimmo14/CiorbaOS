# fix-visuals
status: done for this round (uncommitted in main tree, feature/polonic)
done: installer slides redrawn (artwork/generate.py slide()), cream background in show.qml; earlier six visual fixes
not done: boot splash black background on installed boots. Cause NOT established, nothing changed. Plymouth 24.004.60 script plugin: only dirty rects reach the screen, so the one-time full-screen paint is lost; trigger unknown. Possible unproven mitigation: call Window.SetBackgroundTopColor periodically (it forces a full repaint).
source: https://launchpad.net/ubuntu/+source/plymouth/24.004.60-1ubuntu7.2 (script-lib-sprite.c, renderers/drm/plugin.c)
untested: slides in real Calamares, CI
