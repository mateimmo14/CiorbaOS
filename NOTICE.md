# Notice

Required Notice: Copyright (c) 2026 mateimmo14 (https://github.com/mateimmo14/CiorbaOS)

The original code and artwork in this repository (the build scripts, Ciorba Store, Bun venit, Gusturi,
the installer module, the generated icons and art) are licensed under the **PolyForm Strict License 1.0.0**: see
[LICENSE](LICENSE). The GNOME Shell extensions are licensed separately under `GPL-2.0-or-later` (see below).
In short: for PolyForm-licensed parts, you may use and copy them for personal and other non-commercial purposes; you may not
distribute them or make changes or new works based on them. Read the license itself; this summary is not the license.

## What the license does NOT cover

CiorbaOS is built on, and its ISO contains, software by other people. Each part keeps its own license, and nothing in
our license limits what those licenses allow you to do with *those* parts:

* **Bors GNOME Shell extensions** (`overlay/usr/share/gnome-shell/extensions/bors-shell@ciorba.os/` and
  `overlay/usr/share/gnome-shell/extensions/tarhon-lock@ciorba.os/`): licensed under the **GNU General Public License
  v2.0 or later (`GPL-2.0-or-later`)** for compatibility with GNOME Shell. The full license text is included in each
  extension's `LICENSE` file (and at `/usr/share/common-licenses/GPL-2` on installed systems).
* **Ubuntu 24.04 and everything installed from its archive** (Linux, GNOME, GTK, libadwaita, Calamares, kitty,
  Plymouth, casper, ...): their own licenses, mostly GPL/LGPL/MIT. Source: <https://archive.ubuntu.com/ubuntu/>
  (source packages) and each package's `/usr/share/doc/<package>/copyright`.
* **Yaru-based themes.** `Ciorba` and `Ciorba-dark` are build-time copies of Yaru-red/Yaru-dark with extra CSS
  appended, so they stay under Yaru's licenses (CC-BY-SA 4.0 / GPL-3.0). The same goes for the Ciorba icon theme
  inheriting from Yaru.
* **xfwm4 window borders.** `Ciorba/xfwm4` and `Ciorba-dark/xfwm4` are build-time recoloured copies of the `xfwm4`
  files of Yaru and Yaru-dark (Ubuntu package `yaru-theme-gtk`, Copyright Canonical Ltd. and others), and stay under
  **GPL-3.0-or-later** (`/usr/share/doc/yaru-theme-gtk/copyright`; full text in `/usr/share/common-licenses/GPL-3`).
* **Flathub apps** offered in Ciorba Store: each app has its own license, shown in its detail view.
* The "ciorbaapps" Calamares module is written to plug into Calamares (GPL-3.0-or-later). If you hold that it is a
  derivative work, it is available under those terms as well.

## Trademarks

CiorbaOS is an independent project. It is **not** an official Ubuntu or Canonical product and is not endorsed by
Canonical, the GNOME Project or any other upstream. "Ubuntu" and the Ubuntu logo are trademarks of Canonical Ltd.; the
name is used here only to say what CiorbaOS is built from ("based on Ubuntu 24.04 LTS"), and the Ubuntu logo is not
shipped. Canonical's policy is at <https://canonical.com/legal/intellectual-property-policy>. Other names (GNOME,
Flathub, Calamares, kitty, ...) belong to their owners.

## Source code for the GPL/LGPL parts

Every release ISO contains GPL/LGPL software from the Ubuntu archive. Its exact source is available from Ubuntu
(`apt source <package>` on an Ubuntu 24.04 system, or <https://archive.ubuntu.com/ubuntu/pool/>); the `.manifest`
file next to each ISO lists every installed package and version. If you cannot get a source package that way, open an
issue at <https://github.com/mateimmo14/CiorbaOS/issues> and the source will be provided to you, for at least three
years after the release.

## Supplied images

`assets/` holds images created by the project owner using AI generation, including the original logo upload
(`assets/logo-original.jpg`), wallpapers, the ciorbafetch photo and the default avatar (not taken from third parties).
Depending on jurisdiction, AI-generated works may have limited or no copyright protection. Original human-authored
artwork such as `assets/logo.svg` and code-drawn graphics are covered by [LICENSE](LICENSE).
