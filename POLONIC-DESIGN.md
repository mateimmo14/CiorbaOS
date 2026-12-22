# Polonic Desktop and multi-edition ISOs: design for CiorbaOS 2.0.0 „Perișoare”

Written 2026-12-22 against `feature/v2` at `c8f85fc` plus the wallpaper work that was still uncommitted then. Other agents keep committing to this branch, so re-check the touched files before each task. Design only; no repo file was changed.

**Marks used here**

- **[V]** checked: read in the repo, in the unpacked noble .debs, in upstream source, or resolved against the noble + noble-updates indexes (main, universe, restricted, multiverse; amd64 and arm64; downloaded 2026-12-22).
- **[CI]** only a CI build or a booted VM can prove it.
- **[HW]** only real hardware can prove it.
- No mark: a design choice.

Package numbers come from my own resolver without Recommends. It approximates apt, so confirm them with `apt-get -s install`.

## 1. Summary

| | Bors (unchanged for users) | Polonic (new) |
|---|---|---|
| Identifier | `DESKTOP=bors` (default) | `DESKTOP=polonic` |
| Base | GNOME 46, GDM, Wayland | XFCE 4.18, LightDM, X11 only |
| ISO | `ciorbaos-2.0.0-<arch>.iso` | `ciorbaos-polonic-2.0.0-<arch>.iso` |
| Resolved size, amd64 | 1377 packages, 3993 MB installed, 1591 MiB of debs | 1204 packages, 2699 MB installed, 1290 MiB of debs |
| Resolved size, arm64 | 1357 / 3677 MB / 1547 MiB | 1188 / 2763 MB / 1314 MiB |
| Squashfs | xz, 1 MiB blocks (as today) | zstd, 256 KiB blocks |
| Session package | `ciorba-desktop` (keeps its name) | `ciorba-desktop-polonic` |

For scale, a rough Plasma list resolves to about 1376 packages and 3255 MB on amd64, so KDE will not be a light edition. The Polonic closure contains no gnome-shell, mutter, gdm3, nautilus or snapd [V].

Main choices:

1. One new package, eight in total. `ciorba-desktop` stays the Bors package, so existing systems need no rename or transition.
2. `packages.py` becomes the only place that says which file belongs to which edition. The build uses the same table to leave other editions' files out of an ISO.
3. The session name `polonic` gives us `/etc/xdg/xdg-polonic/`, a config layer read only in that session. No packaged XFCE file is edited.
4. If Bors is installed, GDM is the login manager. GNOME Shell cannot lock the screen without it [V].
5. Each ISO carries the other edition's small `ciorba-desktop*` .deb, so the installer option works before the APT repo has v2.

## 2. Edition switch

`build/config.env`:

```sh
DESKTOP="${DESKTOP:-bors}"
case "$DESKTOP" in
    bors)    DESKTOP_NAME="Bors Desktop";    ISO_EDITION="";         ISO_LABEL="CIORBAOS_2_0" ;;
    polonic) DESKTOP_NAME="Polonic Desktop"; ISO_EDITION="-polonic"; ISO_LABEL="CIORBAOS_2_0_POLONIC" ;;
    *) echo "Unknown DESKTOP: $DESKTOP" >&2; exit 1 ;;
esac
ISO_NAME="ciorbaos${ISO_EDITION}-${OS_VERSION}-${ARCH}.iso"
```

- `ciorbaos-polonic-…` (edition before version) lets the glob `ciorbaos-[0-9]*` still mean Bors only.
- Labels stay under the 32-character ISO 9660 limit.
- `build/stages/40-customize.sh` starts the chroot with `env -i`, so `DESKTOP` must be passed explicitly next to `ARCH` and `MIRROR` [V].
- `setup.sh` writes `/etc/ciorba/edition` with one line, `DESKTOP=polonic`. No package owns it. A missing file means `bors`, which covers every existing install.
- Edition-specific build steps move to `build/chroot/desktop-bors.sh` and `build/chroot/desktop-polonic.sh`; `setup.sh` runs `desktop-$DESKTOP.sh`. KDE later adds one list, one hook, one package and one `case` branch.
- `build/raspi5/customize.sh` stays Bors only. It uses sed on `linux-image-generic`, `grub2-common`, `grub-common` and `efibootmgr` in `packages.list` [V], so those four lines must stay in the common list.

## 3. APT packages

### 3.1 Ownership

| Package | Change | Owns after v2 |
|---|---|---|
| `ciorba-desktop` | stays = Bors | extension, `gnome-session/`, `wayland-sessions/bors.desktop`, `xsessions/bors.desktop` (listed file by file), `90_ciorba.gschema.override`, `ciorba-settings`, `lib/ciorba/settings`, desktop-directories. **New:** `usr/lib/systemd/user/gnome-session@bors.target.d/bors.session.conf`, `os.ciorba.Connect.desktop` |
| `ciorba-desktop-polonic` | **new** | `usr/share/xsessions/polonic.desktop`, `etc/xdg/xdg-polonic/**`, `etc/X11/Xsession.d/56ciorba-polonic`, `usr/share/lightdm/lightdm.conf.d/60-ciorba-polonic.conf`, `usr/share/lightdm/lightdm-gtk-greeter.conf.d/50-ciorba.conf`, `usr/share/glib-2.0/schemas/91_ciorba-polonic.gschema.override`, `usr/lib/ciorba/polonic/**` |
| `ciorba-release` | gains files | as today + `rename-apps.py`, `langpatch.py` (from desktop; `rebrand.sh`, their caller, is already here), `usr/share/ciorba/translations/` (in no package today, so installed systems never get new strings), `set-display-manager` |
| `ciorba-gusturi` | gains a file | as today + `ciorba_session.py` next to `ciorba_look.py` |
| `ciorba-tools` | loses files | as today − `os.ciorba.Connect.desktop` |
| `ciorba-themes`, `ciorba-store`, `ciorba-screensavers` | same files | themes also builds the xfwm4 themes |

Two existing traps [V]:

- `packages.py` takes `usr/share/xsessions` and `usr/share/wayland-sessions` as whole directories. A new `polonic.desktop` would silently land in `ciorba-desktop`, so the files must be listed one by one.
- `gnome-session@bors.target.d/bors.session.conf` is in no package. Bors added to a Polonic system would lack it.

### 3.2 Dependencies

```text
ciorba-desktop
  Depends:  gnome-shell, gnome-control-center, libglib2.0-bin, gir1.2-soup-3.0, ciorba-store,
            tesseract-ocr, tesseract-ocr-ron, gnome-shell-extension-gsconnect
  Recommends: ciorba-screensavers
  Provides: ciorba-desktop-environment
  Breaks/Replaces: ciorba-tools (<< 2~)          # Connect.desktop moved here

ciorba-desktop-polonic
  Depends:  xfce4-session, xfce4-panel, xfwm4, xfdesktop4, xfce4-settings, xfconf, xfce4-notifyd,
            xfce4-power-manager, xfce4-power-manager-plugins, xfce4-pulseaudio-plugin,
            xfce4-whiskermenu-plugin, xfce4-screensaver, thunar, xfce4-terminal,
            policykit-1-gnome, libnotify-bin, libglib2.0-bin, ciorba-store
  Provides: ciorba-desktop-environment

ciorba-tools
  Depends:  ciorba-gusturi, python3, xdg-utils, mpv        # gsconnect removed

ciorba-release
  Depends:  ciorba-desktop | ciorba-desktop-environment, ciorba-themes, ciorba-store, ciorba-gusturi,
            ciorba-tools, ca-certificates, systemd-zram-generator, earlyoom
  Breaks/Replaces: ciorba-desktop (<< 2~)        # rename-apps.py, langpatch.py moved here
```

Why it is shaped this way:

- With `ciorba-desktop` first in the alternative, apt keeps Bors on GNOME systems. Polonic systems satisfy the virtual package.
- `gsconnect` depends on gnome-shell [V], so `ciorba-tools` must drop it. The Bors package picks it up, which also stops autoremove from taking it away on old installs.
- `gnome-session-canberra` pulls only libcanberra and GTK3 [V]. It can stay in `ciorba-themes`.
- `ciorba-desktop-polonic` does not depend on `lightdm`, because it must also sit on a Bors system that keeps GDM. LightDM comes from the ISO list; our two LightDM config files do nothing without it.
- `libnotify-bin` is for the update notifier in section 6.6.

### 3.3 Versions

Component versions are `1.<commit count>` today [V]. Change the prefix to `2.` for all of them. Then `(<< 2~)` in Breaks/Replaces is a fixed bound that covers every v1 build and never needs editing again. The release package is already `2.0.0+N`.

### 3.4 `packages.py` features to add

- `PROVIDES`, `BREAKS` and `REPLACES` tables, written to the control file.
- `EDITIONS = {"bors": ["desktop", "screensavers"], "polonic": ["desktop-polonic"]}`.
- `--exclude-list <desktop>`: prints overlay and art paths owned only by other editions. Stage 40 feeds this to rsync.
- `--components`: prints the names once. `repository.sh`, `refresh-component.sh` and `apt-smoke.sh` read it instead of three hard-coded loops, and the assert compares with that count (eight).
- The `:ubuntu` section duplication stays only for `90_…`. The Polonic override is written with explicit `:XFCE` sections.

### 3.5 Upgrade safety

- Store and `store-helper` already use `apt-get dist-upgrade` [V], so new dependencies and Breaks can be resolved. Plain `apt upgrade` in a terminal may hold these packages back; that is harmless.
- `refresh-component.sh` (from `update-package.yml`) reads each package from the previous signed index and fails if one is missing [V]. Until the first full v2 publish it must fail with a clear message such as "run a full v2 release first", never publish half a split.
- The debs and the APT repo are published once per release, from the amd64 Bors job.

`tests/apt-smoke.sh` additions:

1. The fixture parser strips commas and splits on spaces [V], so it breaks on `|` and `(<< 2~)`. Parse alternatives by taking the first, and drop version bounds.
2. 1.x GNOME system → dist-upgrade: nothing removed, all installed components upgraded, `ciorba-desktop-polonic` not installed, gsconnect still installed.
3. Polonic system: installing `ciorba-release` and `ciorba-desktop-polonic` selects neither `ciorba-desktop` nor `gnome-shell`.
4. Both editions together: no file conflict.
5. Each file that moved between components is covered by a Replaces and a Breaks.

A real upgrade of an installed 1.1 system is [CI]/VM work.

## 4. Package lists

Layout: `build/packages.list` (common), `build/packages-<arch>.list` (as today), `build/packages-<desktop>.list`, `build/packages-<desktop>-<arch>.list` (optional).

### 4.1 `build/packages-bors.list` (moved out of the common list)

```text
ubuntu-session gdm3 gnome-shell gnome-shell-extension-ubuntu-dock gnome-shell-extension-appindicator
gnome-shell-extension-desktop-icons-ng gnome-shell-extension-ubuntu-tiling-assistant
gnome-control-center gnome-settings-daemon nautilus python3-nautilus kitty xdg-desktop-portal-gnome
xdg-user-dirs-gtk yaru-theme-gnome-shell gnome-backgrounds ubuntu-wallpapers fonts-cantarell
ibus ibus-gtk3 ibus-gtk4 im-config gnome-bluetooth-3-common gnome-bluetooth-sendto gnome-user-docs-ro
gir1.2-gnomedesktop-4.0 gir1.2-gsound-1.0 gir1.2-upowerglib-1.0 gnome-text-editor gnome-calculator
gnome-system-monitor gnome-logs eog totem evince gnome-font-viewer gnome-characters
gnome-shell-extension-prefs yelp deja-dup gnome-shell-extension-gsconnect sshfs tesseract-ocr
tesseract-ocr-ron fwupd fprintd libpam-fprintd modemmanager network-manager-openvpn-gnome
xcursor-themes chafa mesa-vulkan-drivers

# --- iso only ---   (not installed when Bors is added to another edition)
wine wine64 tesseract-ocr-eng gnome-tweaks printer-driver-gutenprint printer-driver-brlaser hplip
```

The `# --- iso only ---` marker lets the installer reuse the file (section 8). A test must prove that common + bors equals today's `packages.list`, so the Bors ISO cannot change by accident.

### 4.2 Common list

Everything else in `packages.list` stays: base system, casper, Plymouth, kernel and firmware, the four boot lines from section 2, zram and earlyoom, Romanian language packs, fonts, xorg, PipeWire, NetworkManager with applet, GTK4/libadwaita bindings, gvfs, gnome-keyring, xdg-desktop-portal-gtk, Yaru GTK/icons/sounds, CUPS with cups-pdf and driverless printing, sane-airscan, avahi, VM guest tools, power-profiles-daemon, Drivere, unattended upgrades, Epiphany, gnome-disk-utility, file-roller, GStreamer codecs, ffmpegthumbnailer, flatpak, mpv, Calamares.

### 4.3 `build/packages-polonic.list`

Every name exists on both arches [V].

```text
# session
xfce4-session xfce4-panel xfwm4 xfdesktop4 xfce4-settings xfconf xfce4-appfinder xfce4-notifyd
xfce4-power-manager xfce4-power-manager-plugins xfce4-pulseaudio-plugin xfce4-whiskermenu-plugin
xfce4-xkb-plugin xfce4-clipman-plugin xfce4-screensaver policykit-1-gnome accountsservice
# files and apps
thunar thunar-volman thunar-archive-plugin tumbler xdg-user-dirs-gtk xfce4-terminal xfce4-taskmanager
xfce4-screenshooter mousepad ristretto galculator evince pavucontrol blueman system-config-printer
# theme and tools
gnome-themes-extra adwaita-icon-theme x11-utils libnotify-bin
# video decoding, both arches
mesa-vdpau-drivers vdpau-driver-all vainfo

# --- iso only ---   (Bors keeps GDM when Polonic is added to it)
lightdm lightdm-gtk-greeter
```

`build/packages-polonic-amd64.list`: `va-driver-all i965-va-driver intel-media-va-driver mesa-va-drivers`

`build/packages-polonic-arm64.list`: `mesa-va-drivers`

- `i965-va-driver`, `intel-media-va-driver` and `xserver-xorg-video-intel` do not exist on arm64 [V].
- i965 serves older Intel graphics, `intel-media-va-driver` newer ones, and Mesa serves AMD. Actual decoding is [HW]. Do not ship `xserver-xorg-video-intel`: leave the generic modesetting driver as default, and treat the old driver as a manual fix for machines that need it.
- Epiphany is the largest optional piece: 134 MB installed and 34 MiB of debs on amd64 (section 12, decision 1).
- `linux-image-generic` hard-depends on `linux-firmware`, so firmware cannot be trimmed cleanly [V].

**Left out on purpose:** Wine (649 MB installed on amd64), OCR, video screensavers, gutenprint/brlaser/hplip, ibus, fwupd, fprintd, modemmanager, OpenVPN dialog, Déjà Dup, Yelp, kitty.

**Not available in noble:** `xfce4-statusnotifier-plugin` (its function is in the 4.18 panel's systray), `xreader` [V].

## 5. Image build

**Stage 40**

1. rsync art, then overlay, each with `--exclude-from` from `packages.py --exclude-list "$DESKTOP"`.
2. Leave ISO-only Bors files (dconf comments, GNOME-only drop-ins) in a small explicit list in the same script.
3. Copy the common, desktop and arch lists that exist.
4. Install only this edition's debs. `setup.sh` runs `dpkg -i /build/debs/*.deb` today [V], which would put `ciorba-desktop` on Polonic.
5. Put the other edition's session .deb and trimmed list in `/usr/share/ciorba/desktops/<id>/` for the installer.

**`desktop-bors.sh`** takes today's GNOME steps out of `setup.sh` unchanged: gdm3, the `:ubuntu` schema duplication, extension schema compile, nautilus and dconf parts.

**`desktop-polonic.sh`**

- writes `/usr/sbin/lightdm` to `/etc/X11/default-display-manager` and preseeds `shared/default-x-display-manager`. LightDM's unit refuses to start if the file names another manager [V];
- sets `graphical.target`;
- sets `x-terminal-emulator` to xfce4-terminal;
- fails the build if gnome-shell or gdm3 is installed.

**Squashfs**

| | Bors | Polonic |
|---|---|---|
| Command | `-comp xz -b 1M` (+ `-Xbcj x86` on amd64) | `-comp zstd -Xcompression-level 19 -b 256K` |
| Reason | the v1.0.0 amd64 ISO was 1834 MiB, 66 MiB under the 1900 MiB split limit; zstd would likely cross it | zstd decompresses with much less CPU, and small blocks waste less RAM on random reads |

Kernel 6.8 has `CONFIG_SQUASHFS_ZSTD=y` [V]. My rough guess for the Polonic ISO is 1.45–1.6 GiB, scaled from the Bors ratio; the real size is [CI]. The Bors ISO also grew since v1.0.0 (OCR in 1.1, new wallpapers), so check it against 1900 MiB in the first run.

**Stage 60**: GRUB titles, `.disk/info` and `branding.desc` use `DESKTOP_NAME`. Keep GRUB's „grafică sigură” entry; old GPUs need it.

## 6. Polonic session

### 6.1 Session and login

`usr/share/xsessions/polonic.desktop`:

```ini
[Desktop Entry]
Name=Polonic Desktop
Comment=Desktopul ușor din CiorbaOS
Exec=startxfce4
TryExec=startxfce4
Type=Application
DesktopNames=XFCE
```

`DesktopNames` stays exactly `XFCE`: XFCE autostarts, gsettings overrides and `xdg-utils` 1.1.3 match that string [V]. Our own code tells the session apart by `DESKTOP_SESSION=polonic`.

- **Config layer.** `/etc/X11/Xsession.d/60x11-common_xdg_path` prepends `/etc/xdg/xdg-$DESKTOP_SESSION` to `XDG_CONFIG_DIRS`. Xubuntu uses this pattern. Both LightDM's wrapper and GDM's `/etc/gdm3/Xsession` source `Xsession.d` [V], so it should work under either manager [CI].
- **LightDM.** `60-ciorba-polonic.conf` contains `[Seat:*]` and `user-session=polonic`.
- **Live autologin.** casper 1.498 `15autologin`: if `/etc/lightdm` exists, it appends a `[SeatDefaults]` block with `autologin-user` and a zero timeout to `lightdm.conf`. It sets no session, so LightDM's `user-session` decides, which is ours [V]. The boot itself is [CI].
- **Greeter.** `50-ciorba.conf` in `/usr/share/lightdm/lightdm-gtk-greeter.conf.d/`: background `default-dark.jpg`, theme `Ciorba-dark`, icons `Ciorba`, cursor `DMZ-White`, font `Ubuntu Sans 11`, clock `%H:%M`, the bowl avatar as default image.
- **KDE note.** casper's SDDM block only knows the stock Kubuntu/Lubuntu session names [V]. A Ciorba KDE edition will need its own live-autologin step.

### 6.2 Environment (`56ciorba-polonic`)

Sourced by every X session, so it must start with a check for `DESKTOP_SESSION=polonic`:

```sh
if [ "$DESKTOP_SESSION" = polonic ]; then
    export GSK_RENDERER="${GSK_RENDERER:-cairo}"
fi
```

GTK 4.14 reads `GSK_RENDERER` before choosing a GL renderer [V]. Cairo avoids slow or broken GL on old GPUs, but scrolling may cost more CPU. Test both on real hardware before fixing the default [HW].

### 6.3 Look

| Setting | Value |
|---|---|
| Panel | one, bottom, 36 px, full width, not hiding |
| Plugins, left to right | whisker menu (bowl icon) · Cămara, Gustă, Oala launchers · tasklist · separator · systray · notifications · xkb · pulseaudio · power · clock `%a %H:%M` |
| Compositor | `use_compositing=false` |
| Window manager | `cycle_preview=false`, `box_move=false`, `box_resize=false`, one workspace, buttons `O\|HMC`, snap to border and tile on edges |
| Theme | GTK `Ciorba-dark`, xfwm4 `Ciorba-dark`, icons `Ciorba`, cursor `DMZ-White`, Ubuntu Sans 11 / Mono 13 |
| Wallpaper | `/usr/share/backgrounds/ciorba/default-dark.jpg` |
| GTK animation | off (`enable-animations=false` in the `:XFCE` override) |

With compositing off, `box_move=false` still redraws window contents while dragging. If that stutters on real hardware, set both `box_*` keys to `true` [HW].

**Files under `etc/xdg/xdg-polonic/`**

- `xfce4/xfconf/xfce-perchannel-xml/`: `xsettings.xml`, `xfwm4.xml`, `xfce4-desktop.xml`, `xfce4-session.xml`, `xfce4-keyboard-shortcuts.xml`, `xfce4-power-manager.xml`, `xfce4-notifyd.xml`, `thunar.xml`, `thunar-volman.xml`
- `xfce4/panel/default.xml`, `xfce4/helpers.rc`, `xfce4/whiskermenu/defaults.rc`, `xfce4/terminal/terminalrc`
- `Thunar/uca.xml`, `mimeapps.list`

**Wallpaper detail.** xfdesktop 4.18 falls back to `/backdrop/screen0/monitor<N>/image-path` when no per-workspace value exists [V, source]. Ship `monitor0` to `monitor3`, with `image-style=5` (zoom).

**xfwm4 theme.** `Yaru` and `Yaru-dark` ship complete xfwm4 themes; `Yaru-red` does not [V]. `ciorba-theme-build.py` copies `Yaru[-dark]/xfwm4` into `Ciorba[-dark]/xfwm4`, rewrites `themerc` colours, and recolours accent pixels with GdkPixbuf, which is already a dependency through GTK. These files are GPL-3+ from Yaru: add a line in `NOTICE.md`.

**gsettings.** `91_ciorba-polonic.gschema.override` has only `[…:XFCE]` sections: `color-scheme`, `gtk-theme`, `icon-theme`, fonts, `enable-animations`. libadwaita apps follow `color-scheme` from there. XFCE does not mirror gsettings [V], so theme changes must be written to both gsettings and xfconf (section 7.1).

### 6.4 App names

Add these to `rename-apps.py`; the real function stays in GenericName and Keywords.

| App (desktop id) | Name | | App (desktop id) | Name |
|---|---|---|---|---|
| `thunar` | Cămara | | `xfce-settings-manager` | Condimente (as on Bors today) |
| `xfce4-terminal` | Oala | | `xfce4-screenshooter` | Poză la oală |
| `org.xfce.mousepad` | Lingura | | `xfce4-clipman` | Tava |
| `org.xfce.ristretto` | Vitrina | | `org.gnome.DiskUtility` | Frigider (as today) |
| `xfce4-taskmanager` | Cuptor | | `org.gnome.FileRoller` | Borcan (as today) |
| `galculator` | Abac | | `org.gnome.Epiphany` | Gustă (as today) |
| `org.gnome.Evince` | Rețetar (as today) | | `pavucontrol` | Volum |
| `mpv` | Televizorul | | `blueman-manager` | Bluetooth |

- Oala is xfce4-terminal here because kitty needs OpenGL, which old GPUs may not provide.
- Our `mpv` launcher copy adds `--hwdec=auto-safe`. On Bors, `mpv` must keep today's name, because Totem is Televizorul there.
- `appicons.py` reuses existing glyphs under new icon names: `org.xfce.thunar`, `org.xfce.terminal`, `org.xfce.mousepad`, `org.xfce.ristretto`, `org.xfce.taskmanager`, `org.xfce.screenshooter`, `org.xfce.settings.manager`, `galculator`, `mpv`, `blueman`, `multimedia-volume-control`.

### 6.5 Romanian

- Catalogs exist for panel, session, settings, terminal, xfwm4, whisker menu, notifyd, screenshooter, ristretto, mousepad, galculator, greeter, blueman, exo, thunar, xfdesktop and power manager [V]. Existing does not mean complete; measure the gaps the way `langpatch` did for GNOME.
- Missing for `ro`: `xfce4-taskmanager`, `xfce4-screensaver`, `pavucontrol` [V]. Add JSON files under `overlay/usr/share/ciorba/translations/ro/`. `langpatch.py` can create a catalog that does not exist [V, code read].

### 6.6 Small helpers

`usr/lib/ciorba/polonic/update-notify`, started from `xdg-polonic/autostart/`: checks `/var/lib/ciorba/updates-count` every 6 hours at most, shows „Sunt actualizări gata de gătit” with a plain line below, and respects the 24-hour rule in `$XDG_STATE_HOME/ciorba/update-notified`. In Bors the extension does this.

### 6.7 Missing on Polonic

| Missing | What the user gets instead |
|---|---|
| Soup gauge and Bors menu, Linguri de înțelepciune, soup events, Pauza de ciorbă, La foc mic | nothing in 2.0 |
| `Super+K` search and converter, `Super+/` sheet as shipped | whisker menu search; the converter still opens in Pipeta |
| Tava (Bors clipboard) | Clipman |
| Citește eticheta (OCR) | nothing |
| Calendarul bucătăriei, desktop widgets, weather | nothing |
| Video screensaver | plain lock screen |
| Mese de lucru, layout modes, tiling presets, Mod concentrare | basic edge tiling in xfwm4 |
| Foc continuu | presentation mode in the power plugin |
| Fără ceapă | „Do not disturb” in notifyd |
| Automatic day/night look, night light | manual look; `redshift-gtk` from the Store |
| Ciorba Connect | nothing |
| Screen colour picker in Pipeta | manual picker, which already has a message for this case [V] |
| Fingerprint login, firmware updates | nothing by default |

## 7. First-party apps and shared scripts

### 7.1 `ciorba_session.py` (new, in `ciorba-gusturi`)

```python
def session() -> str            # "bors" | "polonic" | "other", from DESKTOP_SESSION, then XDG_CURRENT_DESKTOP
def edition(path="/etc/ciorba/edition") -> str     # what the ISO was; "bors" if missing
def apply_theme(gtk, icons, dark) -> bool          # xfconf: xsettings /Net/ThemeName, /Net/IconThemeName, xfwm4 /general/theme
def apply_wallpaper(path) -> bool                  # every existing last-image + monitorN/image-path
```

xfconf goes through `xfconf-query` as an argument list, never a shell. Tests use a fake `xfconf-query`.

**Rule:** decide what to show by session, never by "is the Bors schema installed". With both desktops installed, the schemas also exist inside a Polonic session [V].

### 7.2 Per app

| App | Works already | Change |
|---|---|---|
| Store | opens without GNOME | section 7.3 |
| Bun venit | opens; Bors schema is optional | header uses the session's desktop name instead of the hard-coded „Bors Desktop”; skip the layout and Mod ușor step and the new weak-PC suggestion; shortcuts for settings, terminal and browser per session; dock wording |
| Gusturi | opens; missing keys hide rows | show only Aspect, Culoare, Fundal and a „Toate setările” button to `xfce-settings-manager`; hide dock, bar, layouts, habits, Mod ușor, night light, touchpad and fractional scaling; recipes apply only look, accent and wallpaper; writes go to gsettings and xfconf |
| `ciorba_look.py` | – | `apply_look` and wallpaper functions call the xfconf adapter; `bors_settings()` returns None in Polonic |
| `ciorba-info`, `ciorbafetch` | open | print „Polonic Desktop”; `--connect` says plainly that it needs Bors |
| `ciorba-settings` | execs gnome-control-center | in Polonic, exec `xfce-settings-manager` or its matching dialog |
| `ciorba-cheatsheet` | static GNOME table | second table for Polonic shortcuts |
| `ciorba-installer` | calls `gnome-disks`, which is in both images | guard with `command -v` |
| `look-sync` | follows gsettings and gtk.css | runs in both sessions; also xfce4-terminal colours |

Accent colour on Polonic: libadwaita apps and our apps follow it. The panel, xfwm4 and GTK3 apps stay tomato. Say so in Gusturi, as on Bors.

### 7.3 Store

- On Polonic: Explore opens on the curated apt apps, the Flathub shelf comes last, and search lists apt results before Flathub. When the same app exists in both, the apt row comes first.
- New optional catalog field `alt`: `{"source": "apt", "ref": "kdenlive"}` for apps whose main entry is a Flatpak. On Polonic the Store uses `alt` when apt has a candidate. `chromium` is not in noble as a .deb [V], so browsers stay Flatpak.
- One plain line in the Flatpak details: „Instalează și componente comune, care pot ocupa câteva sute de MB.” Show it for every Flatpak when no runtime is installed yet.
- `PROTECTED_APT` is duplicated in the Store and in `store-helper`; a test keeps them equal [V]. Add `lightdm.*`, `xfce4-(session|panel|settings|terminal|power-manager|notifyd)`, `xfwm4`, `xfdesktop4`, `xfconf`, `thunar`, `policykit-1-gnome`, and now also `sddm.*` and `plasma-(desktop|workspace)`.

### 7.4 Autostart and live session

- `ciorba-live-session`, `ciorba-look-sync`, `os.ciorba.Welcome-autostart` and `libcanberra-login-sound` are `OnlyShowIn=GNOME`. Change them to `GNOME;XFCE;`. The login sound entry is an override of a packaged file; keep the rest identical.
- `live-session.sh` branches on session. In Polonic:
  - trust the installer icon with `chmod +x` and `gio set -t string FILE metadata::xfce-exe-checksum <sha256>`. libxfce4util checks exactly this key [V]; the effect on the desktop is [CI];
  - turn off thunar-volman automount and the screensaver lock through xfconf.
- **Blueman leaks into Bors.** `blueman-applet`'s autostart has no desktop restriction [V]. When both desktops are installed, Bors would show a second Bluetooth applet. `rename-apps.py` must handle it (section 8.4).

### 7.5 `rebrand.sh`

Hide the stock `xfce.desktop` session the same way it hides the `ubuntu` and `gnome` sessions.

### 7.6 earlyoom

The committed `--avoid` list already protects `xfce4-session`, `xfwm4` and `lightdm` [V]. Add `xfce4-panel`, `xfsettingsd`, `xfdesktop` and `polkit-gnome-au` (process names are cut at 15 characters).

## 8. Installer: extra desktops

### 8.1 Page

A third `packagechooserq` instance, `desktops`, between `presets` and `apps`:

- `modules/packagechooser_desktops.conf`, `branding/ciorba/Desktops.qml`, `Desktops.js`; ids land in global storage as `packagechooser_desktops`, like today's pages [V, code read].
- The page lists every edition except the current one. The build writes `Desktops.js` content per edition.
- Title: „Mai vrei un desktop în oală?”. Plain line: „Poți instala și alt desktop. Îl alegi la autentificare. E nevoie de internet.”

| On | Offers | Extra download | Extra disk |
|---|---|---|---|
| Bors ISO | Polonic Desktop | 12 MiB (amd64), 12 MiB (arm64) | about 70 MB |
| Polonic ISO | Bors Desktop | 207 MiB (amd64), 206 MiB (arm64) | about 700–730 MB |

Those numbers leave out each list's `iso only` part [V, resolver]. On the Polonic ISO add one plain warning: „Bors Desktop e gândit pentru calculatoare cu cel puțin 4 GB de memorie.” (threshold: owner, decision 9).

### 8.2 Job

Extend `ciorbaapps`; keep it non-fatal:

1. Read `/usr/share/ciorba/desktops/<id>/packages.list` and the session .deb beside it.
2. Check free space: list size plus 1 GiB. If short, skip the desktop and record it.
3. `apt-get install --no-install-recommends` the list and the local .deb. Unlike apps, treat this as **one transaction with no per-package fallback**: half a desktop is worse than none.
4. On failure, write a `desktop:<id>` line to `/var/lib/ciorba/apps-not-installed`. Bun venit shows a retry banner. The Store must ignore this line, as it does `drivere`.
5. Run `set-display-manager` (8.3), then the rename step.
6. Order: desktops first, then apps.

Why the .deb is on the ISO: an ISO from a feature branch would otherwise ask the public APT repo for packages that are not published yet, so the feature could never be tested before release.

Two existing problems to fix in the same job [V]:

- `chosen_packages` always appends `ciorba-screensavers`. Make that Bors only.
- `users.conf` shows the automatic-login checkbox, but no `displaymanager` module runs, so it does nothing. Write the login manager's autologin config from this job (decision 6).

Presets need per-edition content: on Polonic use `libreoffice-gtk3` instead of `libreoffice-gnome`, and remove the „include Wine” text and GNOME-only names.

### 8.3 Login manager

`/usr/lib/ciorba/set-display-manager` (new, in `ciorba-release`), called by the job and safe to run again:

- Priority: `gdm3` > `sddm` > `lightdm`, among those installed.
- Preseed `shared/default-x-display-manager`, write `/etc/X11/default-display-manager`, relink `display-manager.service`. On its own, a second login manager installed noninteractively leaves the first one active [V, postinst read].
- Reason for GDM first: GNOME Shell 46 asks `org.gnome.DisplayManager` before it offers locking [V]. Bors under LightDM could not lock the screen.

| ISO | Added | Login manager | Default session |
|---|---|---|---|
| Bors | – | GDM | bors |
| Bors | Polonic | GDM (LightDM is not installed) | bors |
| Polonic | – | LightDM | polonic |
| Polonic | Bors | **GDM** | polonic |

The default session is written per user into AccountsService (`Session=` and `XSession=`) next to the existing avatar step. That GDM and LightDM honour it on first login is [CI]/VM.

`shellprocess_cleanup.conf` enables `gdm3` by name today; replace that with `set-display-manager`.

### 8.4 Duplicate apps

Only when both editions are installed, `rename-apps.py` adds `OnlyShowIn` to its `/usr/local/share/applications` copies: `GNOME;` for Nautilus, kitty, Text Editor, Calculator, System Monitor, eog, Totem, GNOME Settings, Tweaks; `XFCE;` for their Polonic counterparts, plus the Blueman autostart. Both sets otherwise share the same Romanian names, and the user would see two „Cămara”. A single-edition Bors system keeps exactly today's files. Default apps per session come from `xdg-polonic/mimeapps.list`.

## 9. CI, release and website

### 9.1 Workflows

Both ISO workflows get `strategy: matrix: desktop: [bors, polonic]`, `fail-fast: false`.

| Item | Now | v2 |
|---|---|---|
| Artifacts, amd64 | `ciorbaos-iso` | `ciorbaos-iso-<desktop>` |
| Artifacts, arm64 | `ciorbaos-iso-arm64` | `ciorbaos-iso-arm64-<desktop>` |
| Boot screenshots | `boot-<mode>` | `boot-<desktop>-<mode>` |
| `ciorba-debs`, APT publish | amd64 | amd64 + `matrix.desktop == 'bors'` only |
| Release job | one per workflow | **still one per workflow**, `needs` all builds, downloads both ISOs |
| Boot tests | bios, uefi, uefi-secureboot | the same three × two desktops; one extra Polonic BIOS run with 2048 MB |

Do not put the release job in the matrix. The release jobs of both workflows share the group `release-<sha>`, and GitHub keeps only one pending job per group, so with four jobs some would be cancelled.

`build-raspi5.yml` stays Bors only.

### 9.2 Scripts

- `release.sh` publishes only the first `*.iso` it finds [V]. Loop over all of them, split each on its own above 1900 MiB, and print exact part names. Today's `cat ciorbaos-*-<arch>.iso.part*` hint would join two editions into one broken file.
- Release notes: one short table saying which ISO suits which PC.
- `boot-test.py` and `install-test.py` match `Reached target .*Graphical Interface`, so Polonic would already pass [V]. Add `Light Display Manager|lightdm|sddm` for clearer logs.
- Add a check that can fail for the right reason: a screenshot taken after login must not be black, and the serial log must not contain `lightdm.service: Failed`.

### 9.3 Website and docs (on `main`)

- `.github/pages/index.html` filters release files by `/amd64/` and `/arm64/` only [V], so Polonic files would mix into the Bors buttons. Group by `/polonic/` first. **This must be on `main` before the v2 release is published.**
- `docs.html` („Which release should I download?”) and README need the two editions.

## 10. Combined risks

| Risk | Effect | Mitigation |
|---|---|---|
| Package split breaks upgrades of existing systems | broken desktop for current users | apt-smoke cases in 3.5; upgrade a real 1.1 VM before release |
| Bors amd64 ISO passes 1900 MiB | split download | read the size in the first CI run; trim Bors extras if needed |
| Other agents are working on the same branch (`packages.py`, `setup.sh`, Bun venit, `ciorba_look.py`) | merge conflicts, lost work | start section 11 only after those changes are committed |
| Login manager switch in the Calamares chroot | no graphical login on a mixed install | unit test with a fake root; two manual VM installs |
| 2 GB target not met | the promise is false | say „usable with 2 GB” publicly only after a real measurement |
| Four ISO builds per push | slower feedback | keep `paths-ignore`; build Polonic only on pushes that touch build or overlay |

**Only CI or hardware can prove:** ISO sizes; zstd live boot; LightDM autologin into `polonic`; the panel, theme and wallpaper as drawn; the trusted installer icon; login manager switching and default session after a real install; RAM use; VA-API/VDPAU decoding; `GSK_RENDERER=cairo` speed; kernel 6.8 on old GPUs; upgrades of real installs.

## 11. Implementation tasks

Files are exclusive within a wave. Start after the current wallpaper and performance work is committed.

On this Mac there is no dpkg and Docker is not running. Checks marked † need Linux, so in practice CI.

### Wave 1 (parallel)

**1. Lists and edition switch** · haiku
- Files: `build/config.env`, `build/packages.list`, `build/packages-bors.list`, `build/packages-polonic{,-amd64,-arm64}.list`, new `tests/package-lists-test.py`
- Do: sections 2 and 4.
- Check: test proves common + bors = the old list, no duplicates, the four raspi lines are in common; `apt-get -s install` for all four combinations†.

**2. Polonic session files** · sonnet
- Files: everything `ciorba-desktop-polonic` owns (3.1), new `tests/polonic-config-test.py`
- Do: sections 6.1–6.3 and 6.6.
- Check: XML and ini parse; every plugin, theme and icon name is known; override compiles with `glib-compile-schemas`; notifier tested with a fake state directory.

**3. Session library** · sonnet
- Files: `overlay/usr/lib/ciorba/ciorba_session.py`, `tests/session-test.py`
- Do: 7.1. Check: unit tests with fake env and fake `xfconf-query`.

**4. Icons** · haiku
- Files: `artwork/appicons.py`
- Do: 6.4 icon names. Check: render `sheet` and look at it.

**5. xfwm4 theme** · sonnet
- Files: `overlay/usr/lib/ciorba/ciorba-theme-build.py`, `NOTICE.md`, `tests/xfwm4-theme-test.py`
- Do: 6.3. Check: build from the Yaru files into a temp directory, compare file lists, look at the PNGs.

**6. Login manager and OOM list** · sonnet
- Files: `overlay/usr/lib/ciorba/set-display-manager`, `overlay/usr/lib/ciorba/set-default-avatar`, the earlyoom drop-in, `tests/memory-test.py`, new `tests/display-manager-test.py`
- Do: 7.6, 8.3. Check: fake root directory; every row of the 8.3 table.

**7. Test harness** · haiku
- Files: `build/ci/boot-test.py`, `build/ci/install-test.py`, `.github/workflows/install-test.yml`
- Do: 9.2 regexes, a memory option, the login failure check. Check: helper unit tests with sample serial logs, actionlint.

### Wave 2 (parallel, after wave 1)

**8. Package split** · opus · needs 2, 3, 6
- Files: `build/updates/{packages.py,repository.sh,refresh-component.sh,README.md}`, `tests/apt-smoke.sh`, new `tests/packages-test.py`
- Do: section 3. Check: packages-test (each overlay file has one owner or is on an ISO-only list, exclude lists correct); apt-smoke†.

**9. Look library and Gusturi** · opus · needs 3
- Files: `ciorba_look.py`, `ciorba-gusturi`, `look-sync`, `tests/gusturi-test.py`, `tests/look-followers-test.py`
- Do: 7.2. Check: existing tests unchanged for Bors; new cases with `DESKTOP_SESSION=polonic` and the Bors schema present; screenshots under Xvfb†.

**10. Bun venit and small tools** · sonnet · needs 3
- Files: `ciorba-welcome`, `ciorba-info`, `ciorbafetch`, `ciorba-settings`, `ciorba-cheatsheet`, `ciorba-installer`, their tests
- Do: 7.2, and the retry banner from 8.2. Uses `ciorba_look`'s existing API only. Check: tests, Xvfb screenshots in both sessions†.

**11. Store** · sonnet · needs 3
- Files: `ciorba-store`, `store-helper`, `catalog.json`, `tests/store-*.py`
- Do: 7.3, ignore `desktop:` lines. Check: store tests; each `alt` package exists in the noble indexes on its arches.

**12. Names, translations, autostart, live session** · sonnet · needs 2
- Files: `rename-apps.py`, `rebrand.sh`, `translations/ro/*`, `overlay/etc/xdg/autostart/*`, `live-session.sh`, `tests/app-grid-test.py`, `tests/langpatch-test.py`
- Do: 6.4, 6.5, 7.4, 7.5, 8.4. Check: tests for three states: Bors only (output identical to today), Polonic only, both.

**13. Installer** · opus · needs 1, 6
- Files: `overlay/etc/calamares/**`, `overlay/usr/share/calamares/branding/ciorba/**`, `ciorbaapps/main.py`, `tests/calamares-apps-test.py`, `tests/tst_extras.qml`
- Do: section 8. Check: fake libcalamares for success, no internet, low disk and apt failure; QML test†.

### Wave 3

**14. Image build** · opus · needs 1, 8, 12, 13
- Files: `build/build.sh`, `build/stages/*`, `build/chroot/setup.sh`, `build/chroot/desktop-{bors,polonic}.sh`, `build/iso/grub.cfg`, `build/raspi5/customize.sh` if needed
- Do: section 5. Check: `bash -n`, shellcheck; a dry run of the rsync file lists into a temp directory shows no Bors file in Polonic and no change for Bors.

**15. Workflows and release** · opus · needs 14
- Files: `.github/workflows/build-iso.yml`, `build-iso-arm64.yml`, `build/ci/release.sh`, new `tests/release-test.sh`
- Do: 9.1, 9.2. Check: actionlint; release.sh with a fake `gh`, two ISOs, one above the split limit.

**16. Docs** · haiku · parallel with 15
- Files: `README.md`, `AGENTS.md`, `tests/README.md`, `docs/CUSTOMIZING.md`
- Do: editions, 6.7, new state files and packages. Check: read-through against the code.

**17. Website** · sonnet · parallel with 15; lands on `main`
- Files: `.github/pages/{index,docs}.html`
- Do: 9.3. Check: open the page locally with a saved API answer for v1 (no Polonic files) and v2.

### Wave 4

**18. Review and first CI run** · opus · needs all
- Read the whole diff, push the feature branch, fix CI, and look at every boot screenshot.
- Then by hand in a VM: install Bors, Polonic, Bors + Polonic, Polonic + Bors; upgrade a 1.1 install through a test APT repo.
- Measure RAM after login on Polonic with 2 GB.

## 12. Decisions for the owner

| # | Question | Recommendation |
|---|---|---|
| 1 | Browser on Polonic | Epiphany („Gustă”) in the image, as on Bors. Firefox from the Store. Firefox as a .deb would mean adding Mozilla's APT repo. |
| 2 | Panel | One bottom bar, like Windows. It suits people coming from an old Windows PC. |
| 3 | GDM replaces LightDM when Bors is added to Polonic | Yes. Otherwise Bors cannot lock the screen. |
| 4 | Drop firmware updates, fingerprint, mobile modems, OpenVPN and extra printer drivers from Polonic | Yes, all of them stay installable. If you expect users with USB modems, keep `modemmanager`. |
| 5 | Backups („Murături”) on Polonic | Leave out of the image and feature it in the Store. |
| 6 | The installer's automatic-login checkbox does nothing today | Fix it in v2 for both editions, off by default. |
| 7 | If one edition fails to build or boot | Block the release. Both editions ship together. |
| 8 | ISO name | `ciorbaos-polonic-2.0.0-<arch>.iso`; the Bors name does not change. |
| 9 | RAM figures shown publicly | „4 GB recomandat, 2 GB minim” for Polonic, only after measuring. Warn below 4 GB when adding Bors. |
| 10 | 32-bit PCs | Not possible on this base: we build amd64 and arm64 only. Say so on the download page. |
