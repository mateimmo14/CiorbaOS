# fix-polonic-look: Polonic boots but shows stock settings (CI run 51070729946)

Status: STARTED. Nothing changed yet.
Seen: the panel in the pictures IS ours (bowl menu, 12 plugins), so XDG_CONFIG_DIRS is right for session
processes. Wallpaper, theme, icons, fonts all come from xfconf, so xfconfd is the suspect (systemd user service).
Next: prove it from the noble packages, fix, then the boot-test check.
