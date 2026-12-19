# Notice

Required Notice: Copyright (c) 2026 mateimmo14 (https://github.com/mateimmo14/CiorbaOS)

The original code and artwork in this repository (the build scripts, Ciorba Store, Bun venit, the Bors extension,
the installer module, the generated icons and art) are licensed under the **PolyForm Strict License 1.0.0**: see
[LICENSE](LICENSE). In short: you may use and copy it for personal and other non-commercial purposes; you may not
distribute it or make changes or new works based on it. Read the license itself; this summary is not the license.

## What the license does NOT cover

CiorbaOS is built on, and its ISO contains, software by other people. Each part keeps its own license, and nothing in
our license limits what those licenses allow you to do with *those* parts:

* **Ubuntu 24.04 and everything installed from its archive** (Linux, GNOME, GTK, libadwaita, Calamares, kitty,
  Plymouth, casper, ...): their own licenses, mostly GPL/LGPL/MIT. Source: <https://archive.ubuntu.com/ubuntu/>
  (source packages) and each package's `/usr/share/doc/<package>/copyright`.
* **Yaru-based themes.** `Ciorba` and `Ciorba-dark` are build-time copies of Yaru-red/Yaru-dark with extra CSS
  appended, so they stay under Yaru's licenses (CC-BY-SA 4.0 / GPL-3.0). The same goes for the Ciorba icon theme
  inheriting from Yaru.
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

`assets/` holds images supplied by the project owner, including the original logo upload, wallpapers, the
ciorbafetch photo and the default avatar. They are covered by the license above only to the extent the project
owner has the rights to them. The current `assets/logo.svg` is part of the project's original artwork.
