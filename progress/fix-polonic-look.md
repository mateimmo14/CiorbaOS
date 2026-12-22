# fix-polonic-look: Polonic boots but shows stock settings (CI run 51070729946)

Status: cause found in the packages, fix written (uncommitted), being proven on throwaway branch ci/polonic-look
(repacks the ISO artifact with the changed files; must be DELETED afterwards, local worktree too).
Cause: xfconfd is started by D-Bus and gets the bus environment. Only package dbus-x11
(Xsession.d/95dbus_update-activation-env) tells the bus about XDG_CONFIG_DIRS, and the ISO has no dbus-x11
(build log). The panel reads its default.xml itself, so only the panel was ours.
Fix: overlay/etc/X11/Xsession.d/96ciorba-polonic (was 56) does the same update, Polonic only.
Also: keyboard ro in the Polonic image, xkb plugin as text, wider desktop icon labels (gtk-extra-3.0.css).
Proven on the probe (run 51082076271): xfconfd has no XDG_CONFIG_DIRS before, our theme/fonts/wallpaper/keyboard after.
Second cause (light Bun venit): no portal offers Settings on XFCE (gtk.portal has UseIn=gnome); libadwaita 1.5 asks
only the portal. Fix: etc/xdg/xdg-polonic/xdg-desktop-portal/portals.conf (default=gtk). Being proven.
boot-test.py: stock_look()/frame_problem() written, no-KVM waits up to the timeout. Next: its tests with fixtures,
Super key check, GDM variant, delete the branch.
