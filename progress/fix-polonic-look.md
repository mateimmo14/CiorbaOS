# fix-polonic-look: Polonic boots but shows stock settings (CI run 51070729946)

Status: cause found in the packages, fix written (uncommitted), being proven on throwaway branch ci/polonic-look
(repacks the ISO artifact with the changed files; must be DELETED afterwards, local worktree too).
Cause: xfconfd is started by D-Bus and gets the bus environment. Only package dbus-x11
(Xsession.d/95dbus_update-activation-env) tells the bus about XDG_CONFIG_DIRS, and the ISO has no dbus-x11
(build log). The panel reads its default.xml itself, so only the panel was ours.
Fix: overlay/etc/X11/Xsession.d/96ciorba-polonic (was 56) does the same update, Polonic only.
Also: keyboard ro in the Polonic image, xkb plugin as text, wider desktop icon labels (gtk-extra-3.0.css).
Next: read the probe, check the light Bun venit, then boot-test.py (stock look check, no-KVM wait).
