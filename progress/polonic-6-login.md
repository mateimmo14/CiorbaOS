# polonic-6-login (TASK 6: login manager + OOM list)
Status: in progress
## Done
- Read design sections 2, 5, 7.6, 8.2, 8.3; found package versions (noble-updates: gdm3 46.2-1ubuntu1~24.04.11, sddm 0.20.0-2ubuntu4.2, accountsservice 23.13.9-2ubuntu6.1; noble: lightdm 1.30.0-0ubuntu14)
## Next
- unpack .debs as data, quote postinst/units; write overlay/usr/lib/ciorba/set-display-manager, fix set-default-avatar, earlyoom --avoid, tests
## Files to touch
overlay/usr/lib/ciorba/{set-display-manager,set-default-avatar}, overlay/usr/lib/systemd/system/earlyoom.service.d/50-ciorba.conf, tests/{memory-test,display-manager-test}.py
## Update 1
- Written: set-display-manager, set-default-avatar fix (Icon inside [User]), earlyoom --avoid, memory-test (passes). Next: tests/display-manager-test.py.
- Facts (noble .debs from http://archive.ubuntu.com/ubuntu/pool): lightdm.service/sddm.service check /etc/X11/default-display-manager; only sddm.service has Alias=display-manager.service; postinsts relink from that file. GDM reads Session=, LightDM reads XSession= (no .desktop suffix).
