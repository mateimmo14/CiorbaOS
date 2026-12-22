# fix-polonic-look: Polonic booted but showed stock settings (CI run 51070729946)

Status: DONE, uncommitted in feature/polonic. Throwaway branch ci/polonic-look and its worktree are deleted.
Proof: the built ISO + changed files, booted in QEMU/KVM on GitHub (runs 51082076271, 51084817458, 51086336262).
1. xfconfd is started by D-Bus; only dbus-x11 (not on the ISO) tells the bus XDG_CONFIG_DIRS. Fix:
   etc/X11/Xsession.d/96ciorba-polonic (replaces 56) does it for Polonic only. Works with LightDM and with GDM.
2. Bun venit was light: no portal offered Settings (gtk.portal has UseIn=gnome) and libadwaita asks only the portal.
   Fix: etc/xdg/xdg-polonic/xdg-desktop-portal/portals.conf.
3. Super opens the menu now (same cause as 1). Panel shows RO.
4. Desktop label "Instalează CiorbaOS" in full on two lines (gtk-extra-3.0.css).
5. boot-test.py fails on a stock look (Polonic ISO, by file name); without KVM it waits up to --timeout.
Untested: arm64/no-KVM wait, a really installed system, the setup.sh keyboard step in a real build.
Follow-ups DONE (run 51088167900): keyboard "ro" moved to build/chroot/setup.sh for both editions (no gsettings default:
gsd-keyboard copies /etc/default/keyboard at the first login when the user has none; Bors live shows [('xkb','ro')]);
every CiorbaOS GTK app sets its window icon; AGENTS.md path; dark Bun venit also confirmed on Bors + Polonic via GDM.

Light look kept the dark wallpaper: FIXED, uncommitted in feature/polonic. Cause (ISO of run 51090105559, probe run
51107811177): gsettings org.gnome.desktop.background gave GNOME's adwaita-l/-d.jpg, files that are not on the ISO, because
90_ciorba (with our pair) belongs to the Bors package. Fix: a [org.gnome.desktop.background:XFCE] section in
91_ciorba-polonic.gschema.override + a test. Proof on the same ISO with the file replaced, run 51109563160: light and dark
again work by look-sync and by apply_look, and a picture set by hand stays. Throwaway branch deleted.
