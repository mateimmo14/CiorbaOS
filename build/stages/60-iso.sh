#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Assemble a hybrid ISO, from USB stick or optical disc.
#   amd64: boots on legacy BIOS *and* UEFI (incl. Secure Boot, thanks to Ubuntu's signed shim + GRUB).
#   arm64: UEFI only (arm64 machines have no BIOS), same signed shim + GRUB chain.
set -euo pipefail
source "$ROOT/build/config.env"

rm -rf "$ISO_DIR"
mkdir -p "$ISO_DIR"/{boot/grub,casper,EFI/boot,EFI/ubuntu,.disk} "$OUT"
if [ "$ARCH" = "amd64" ]; then mkdir -p "$ISO_DIR/boot/grub/i386-pc"; fi

# ---- live system ------------------------------------------------------------
cp "$WORK/boot/vmlinuz"                "$ISO_DIR/casper/vmlinuz"
cp "$WORK/boot/initrd"                 "$ISO_DIR/casper/initrd"
cp "$WORK/casper/filesystem.squashfs"  "$ISO_DIR/casper/filesystem.squashfs"
cp "$WORK/filesystem.manifest"         "$ISO_DIR/casper/filesystem.manifest"
cp "$WORK/filesystem.size"             "$ISO_DIR/casper/filesystem.size"

# ---- disc identity (GRUB finds the disc via /.disk/info) -----------------------
disc_name="$OS_NAME $OS_VERSION"
if [ -n "$OS_CODENAME" ]; then
  disc_name="$disc_name \"$OS_CODENAME\""
fi
echo "$disc_name - $DESKTOP_NAME - Release $ARCH ($(date -u +%Y%m%d))" > "$ISO_DIR/.disk/info"
echo "full_cd/single" > "$ISO_DIR/.disk/cd_type"
touch "$ISO_DIR/ciorbaos"

# ---- GRUB: config, theme bits, BIOS image -----------------------------------
# The serial console of the "debug" menu entry differs: x86 PCs use the 16550 UART (ttyS0),
# QEMU's arm64 "virt" machine (and most arm64 servers) use the PL011 UART (ttyAMA0).
case "$ARCH" in
  amd64) SERIAL_CONSOLE="ttyS0,115200" ;;
  arm64) SERIAL_CONSOLE="ttyAMA0,115200" ;;
esac
sed -e "s/@OS_NAME@/$OS_NAME/g" -e "s/@OS_VERSION@/$OS_VERSION/g" -e "s/@OS_CODENAME@/$OS_CODENAME/g" \
    -e "s/@DESKTOP_NAME@/$DESKTOP_NAME/g" -e "s/@SERIAL_CONSOLE@/$SERIAL_CONSOLE/g" \
    "$ROOT/build/iso/grub.cfg" > "$ISO_DIR/boot/grub/grub.cfg"
cp "$ART/grub-bg.png" "$ISO_DIR/boot/grub/ciorba.png"
cp /usr/share/grub/unicode.pf2 "$ISO_DIR/boot/grub/unicode.pf2"

if [ "$ARCH" = "amd64" ]; then
  cp /usr/lib/grub/i386-pc/*.mod /usr/lib/grub/i386-pc/*.lst "$ISO_DIR/boot/grub/i386-pc/"

  grub-mkimage -O i386-pc-eltorito -o "$ISO_DIR/boot/grub/i386-pc/eltorito.img" \
    -p /boot/grub \
    biosdisk iso9660 part_msdos part_gpt normal configfile search search_label search_fs_file \
    ls cat echo test true linux gfxterm gfxmenu png video all_video font
fi

# ---- UEFI: signed shim + signed GRUB, small FAT image for the El Torito entry --
case "$ARCH" in
  amd64)
    SHIM=/usr/lib/shim/shimx64.efi.signed
    MM=/usr/lib/shim/mmx64.efi.signed
    MM_FALLBACK=/usr/lib/shim/mmx64.efi
    GRUBEFI=/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed
    EFI_SHIM_NAME=bootx64.efi; EFI_GRUB_NAME=grubx64.efi; EFI_MM_NAME=mmx64.efi ;;
  arm64)
    SHIM=/usr/lib/shim/shimaa64.efi.signed
    MM=/usr/lib/shim/mmaa64.efi.signed
    MM_FALLBACK=/usr/lib/shim/mmaa64.efi
    GRUBEFI=/usr/lib/grub/arm64-efi-signed/grubaa64.efi.signed
    EFI_SHIM_NAME=bootaa64.efi; EFI_GRUB_NAME=grubaa64.efi; EFI_MM_NAME=mmaa64.efi ;;
esac
for f in "$SHIM" "$GRUBEFI"; do [ -f "$f" ] || { echo "missing $f" >&2; exit 1; }; done
[ -f "$MM" ] || MM="$MM_FALLBACK"

cp "$SHIM"    "$ISO_DIR/EFI/boot/$EFI_SHIM_NAME"
cp "$GRUBEFI" "$ISO_DIR/EFI/boot/$EFI_GRUB_NAME"
cp "$MM"      "$ISO_DIR/EFI/boot/$EFI_MM_NAME" || true

# Tiny bootstrap config: find the disc, then load the real grub.cfg from it.
# Ubuntu's signed GRUB looks for its config next to itself, so we drop it in
# both places it may look.
cat > "$ISO_DIR/EFI/boot/grub.cfg" <<'EOF'
search --set=root --file /ciorbaos
set prefix=($root)/boot/grub
configfile ($root)/boot/grub/grub.cfg
EOF
cp "$ISO_DIR/EFI/boot/grub.cfg" "$ISO_DIR/EFI/ubuntu/grub.cfg"

EFI_IMG="$WORK/efi.img"
rm -f "$EFI_IMG"
dd if=/dev/zero of="$EFI_IMG" bs=1M count=16 status=none
mkfs.vfat -n CIORBA_EFI "$EFI_IMG" >/dev/null
mmd   -i "$EFI_IMG" ::/EFI ::/EFI/boot ::/EFI/ubuntu
mcopy -i "$EFI_IMG" "$ISO_DIR"/EFI/boot/*   ::/EFI/boot/
mcopy -i "$EFI_IMG" "$ISO_DIR"/EFI/ubuntu/* ::/EFI/ubuntu/
cp "$EFI_IMG" "$ISO_DIR/boot/grub/efi.img"

# ---- checksums for the "check disc" menu entry --------------------------------
( cd "$ISO_DIR" && find . -type f ! -name md5sum.txt ! -path './boot/grub/i386-pc/*' ! -path './isolinux/*' -print0 \
    | sort -z | xargs -0 md5sum > md5sum.txt )

# ---- the ISO ------------------------------------------------------------------
ISO="$OUT/$ISO_NAME"
rm -f "$ISO"
case "$ARCH" in
  amd64)
    xorriso -as mkisofs \
      -r -V "$ISO_LABEL" -o "$ISO" \
      -J -joliet-long -cache-inodes -iso-level 3 \
      --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img \
      --mbr-force-bootable \
      -partition_offset 16 \
      -append_partition 2 28732ac11ff8d211ba4b00a0c93ec93b "$EFI_IMG" \
      -appended_part_as_gpt \
      -iso_mbr_part_type a2a0d0ebe5b9334487c068b6b72699c7 \
      -c /boot.catalog \
      -b /boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
      -eltorito-alt-boot \
      -e '--interval:appended_partition_2:::' -no-emul-boot \
      "$ISO_DIR" ;;
  arm64)
    # UEFI only: no x86 MBR code and no BIOS El Torito image. The firmware finds the EFI System
    # Partition (the appended GPT partition 2) on a USB stick, or the El Torito EFI entry on a disc.
    xorriso -as mkisofs \
      -r -V "$ISO_LABEL" -o "$ISO" \
      -J -joliet-long -cache-inodes -iso-level 3 \
      -partition_offset 16 \
      -append_partition 2 28732ac11ff8d211ba4b00a0c93ec93b "$EFI_IMG" \
      -appended_part_as_gpt \
      -c /boot.catalog \
      -e '--interval:appended_partition_2:::' -no-emul-boot \
      "$ISO_DIR" ;;
esac

( cd "$OUT" && sha256sum "$ISO_NAME" > "$ISO_NAME.sha256" )
cp "$WORK/filesystem.manifest" "$OUT/$ISO_NAME.manifest"
ls -lh "$OUT"
