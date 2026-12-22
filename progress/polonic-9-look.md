# Task 9: look library and Gusturi (Polonic)
Status: first part committed (ac26e30). Follow-up DONE, not committed: look-sync aligns theme, icons, window borders and wallpaper with the saved look at Polonic login (only when xfconf has Ciorba or Ciorba-dark). Pair logic moved to ciorba_session.apply_wallpaper_of_look; wallpaper_dir and accent_wallpaper_pair to ciorba_theme (ciorba_look still exports the names).
Done: ciorba_look.py, ciorba-gusturi, look-sync, new Polonic cases in both test files. look-followers-test 13/13 on macOS; Polonic logic also checked with stubbed gi.
Next: run tests/gusturi-test.py under Xvfb (CI) and look at the gusturi-polonic-*.png screenshots.
Key facts
- On Polonic gsettings remembers the light/dark wallpaper pair, xfconf shows the image of the current look. xfconf is written before gsettings.
- xfce4-terminal 1.1.3 keeps colours in the xfconf channel "xfce4-terminal"; terminalrc is imported only while that channel does not exist
  (terminal/terminal-preferences.c, https://gitlab.xfce.org/apps/xfce4-terminal). So look-sync never creates the channel. Task 2 now ships xfce-perchannel-xml/xfce4-terminal.xml with the same colours, so the channel always exists.
- The settings binary is xfce4-settings-manager; only the desktop id is xfce-settings-manager.desktop.
Untested: anything with GTK or a real XFCE session.
