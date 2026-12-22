# Task 9: look library and Gusturi (Polonic)
Status: code written in ciorba_look.py, ciorba-gusturi, look-sync; tests being written.
Half-done: tests/gusturi-test.py and tests/look-followers-test.py cases for DESKTOP_SESSION=polonic.
Next: run what runs without GTK, then report.
Key facts
- On Polonic gsettings remembers the light/dark wallpaper pair, xfconf shows the image of the current look. xfconf is written before gsettings.
- xfce4-terminal 1.1.3 keeps colours in the xfconf channel "xfce4-terminal"; terminalrc is imported only while that channel does not exist
  (terminal/terminal-preferences.c, https://gitlab.xfce.org/apps/xfce4-terminal). So look-sync never creates the channel. Better for task 2: ship xfce-perchannel-xml/xfce4-terminal.xml instead of terminalrc.
- The settings binary is xfce4-settings-manager; only the desktop id is xfce-settings-manager.desktop.
Untested: anything with GTK or a real XFCE session.
