# polonic-6-login (TASK 6: login manager + OOM list)
Status: DONE (uncommitted, in the local feature/polonic checkout)

## Files
overlay/usr/lib/ciorba/set-display-manager (new), overlay/usr/lib/ciorba/set-default-avatar (Icon= now goes inside [User]),
overlay/usr/lib/systemd/system/earlyoom.service.d/50-ciorba.conf, tests/memory-test.py, tests/display-manager-test.py (new).
Both tests pass on macOS.

## Still for other tasks
- Task 13: the ciorbaapps job runs, in the target, `/usr/lib/ciorba/set-display-manager [--session <iso edition>] [--autologin <globalstorage autoLoginUser>]`,
  only if a desktop was added (--session) or autologin was ticked (--autologin); outside any no-apps/no-internet early return; non-fatal.
- Task 13: in shellprocess_cleanup.conf replace `systemctl enable NetworkManager gdm3 || true` with
  `systemctl enable NetworkManager || true` and `/usr/lib/ciorba/set-display-manager || true`.
- Task 8: package set-display-manager in ciorba-release.

## Facts
- noble packages (http://archive.ubuntu.com/ubuntu/pool): gdm3 46.2-1ubuntu1~24.04.11, lightdm 1.30.0-0ubuntu14, sddm 0.20.0-2ubuntu4.2.
- lightdm.service and sddm.service check /etc/X11/default-display-manager; only sddm.service has Alias=display-manager.service; postinsts relink from that file.
- GDM reads Session=, LightDM reads XSession=, both without .desktop.
- Calamares 3.3.5 sets global storage autoLoginUser (src/modules/users/Config.cpp).

## Untested (needs real install)
Login manager switch, default session on first login, autologin, upgrade behaviour.
