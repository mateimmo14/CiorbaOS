# Task 14: image build (design 5, 11.14)

Status: DONE, uncommitted, waiting for review. Both editions pass the local dry run; nothing was built or booted.

Files: build/build.sh (comment), build/stages/{40,50,60}, build/chroot/{setup,desktop-bors,desktop-polonic}.sh, build/iso/grub.cfg,
build/packages-polonic.list (xinput), build/updates/packages.py + tests/packages-test.py (Nautilus extension now in ciorba-desktop),
new tests/image-build-test.py (runs stage 40 for both editions and arches with stand-ins for mount, chroot, dpkg-deb).

## For the workflows (task 15)
- `sudo env DESKTOP=<id> ... build/build.sh`; output is out/$ISO_NAME (+ .sha256, .manifest); apt-debs/ gets all eight packages in both editions.
- .disk/info, the first GRUB entry and the installer's versionedName now contain the desktop name.

## Facts
- casper 1.498 15autologin writes the live user into /etc/lightdm/lightdm.conf ([SeatDefaults]) and sets no session, so user-session=polonic decides.
  LightDM 1.30 still accepts [SeatDefaults] (it only warns).
- lightdm.service has no [Install]; display-manager.service is a link made by the postinst. The image runs set-display-manager and checks the result.
- Resolver over the noble indexes: Polonic 1205 packages (amd64), 1189 (arm64), no gnome-shell/gdm3; every dependency of our packages is covered.

## Only CI can prove
apt/dpkg in the chroot, theme build, initramfs, zstd squashfs, ISO sizes, LightDM and automatic login, both boots, Raspberry Pi image.
shellcheck was not available.
