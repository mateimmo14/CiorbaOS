#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# No host package state changes. Needs dpkg-dev, apt-utils, gnupg and fakeroot (unless root). Use an ephemeral test signer and a local file: archive.
set -Eeuo pipefail
trap 'echo "apt-smoke.sh: line $LINENO failed: $BASH_COMMAND" >&2' ERR
. ./build/config.env
repo=$PWD
art=$(realpath "${1:?pass the rendered artwork root}")
mapfile -t components < <(python3 -I build/updates/packages.py --components)
test "${#components[@]}" -gt 0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GNUPGHOME="$work/keys"
mkdir -m 700 "$GNUPGHOME"
gpg --batch --passphrase '' --quick-generate-key 'Piper CI <ci@example.invalid>' ed25519 sign 1d
gpg --armor --export > "$work/test.asc"
python3 -I build/updates/packages.py "$art" "$work/debs" "$OS_VERSION" "$OS_CODENAME" --key "$work/test.asc"
# The ISO installs these components together. Shared directories are fine, but
# two packages owning the same file makes dpkg fail during chroot setup.
for deb in "$work"/debs/*.deb; do
    dpkg-deb --fsys-tarfile "$deb" | tar -tf - | sed '/\/$/d'
done > "$work/package-paths"
duplicates=$(sort "$work/package-paths" | uniq -d)
if [[ -n "$duplicates" ]]; then
    printf 'Files owned by more than one CiorbaOS package:\n%s\n' "$duplicates" >&2
    exit 1
fi
CIORBA_APT_PRIVATE_KEY=$(gpg --armor --export-secret-keys) bash build/updates/repository.sh "$work/debs" "$work/site"
cd "$work"
mkdir -p lists/partial cache/archives/partial empty
touch status
cat >apt.conf <<END
Dir::Etc::Parts "$work/empty";
Dir::Etc::sourceparts "-";
Dir::Etc::sourcelist "$work/repo.list";
Dir::State::lists "$work/lists";
Dir::State::status "$work/status";
Dir::Cache "$work/cache";
Acquire::Languages "none";
APT::Sandbox::User "$(id -un)";
Debug::NoLocking "true";
END
export APT_CONFIG=$work/apt.conf
for arch in amd64 arm64; do
    echo "deb [arch=$arch signed-by=$work/test.asc] file:$work/site stable main" > repo.list
    apt-get --error-on=any -o APT::Architecture=$arch update
    mkdir "$arch"
    cd "$arch"
    for name in "${components[@]}"; do
        apt-get -o APT::Architecture=$arch download "ciorba-$name"
        cmp ciorba-"$name"_*.deb ../debs/ciorba-"$name"_*.deb
        dpkg-deb -x ciorba-"$name"_*.deb ../root
    done
    cd ..
done
cmp test.asc root/usr/share/keyrings/ciorba.asc
grep -Fx 'URIs: https://os.ciorba.me/apt/' root/etc/apt/sources.list.d/ciorba.sources
grep -Fx 'Pin: origin os.ciorba.me' root/etc/apt/preferences.d/ciorba.pref
test -x root/usr/lib/ciorba/settings/update-manager
test -x root/usr/bin/ciorba-store
test -s root/usr/share/backgrounds/ciorba/iarna.jpg
grep -Fx "OS_VERSION=\"$OS_VERSION\"" root/usr/lib/ciorba/release.env
grep -Fx "OS_CODENAME=\"$OS_CODENAME\"" root/usr/lib/ciorba/release.env

# --- upgrades and installs, simulated ------------------------------------------------------------------
# Every external dependency exists in a small fake Ubuntu archive, so a plan shows when apt wants to pull one in.
# The Noble solver check separately validates that those packages are real.
# Dependency names on stdin: first alternative, no version bounds, no own packages.
externals() { tr ',' '\n' | sed -e 's/|.*//' -e 's/([^)]*)//' -e 's/[[:space:]]//g' | grep -v -e '^ciorba-' -e '^$' | sort -u; }
stanza() {  # name, extra field lines...
    printf 'Package: %s\nArchitecture: all\nVersion: 1\nMaintainer: x\nDescription: fixture\n' "$1"
    # As in Ubuntu: this one would drag GNOME Shell into Polonic. The archive and the installed system must
    # say the same, or apt takes them for different builds of version 1 and plans an upgrade.
    [[ $1 != gnome-shell-extension-gsconnect ]] || echo 'Depends: gnome-shell'
    shift
    if (($#)); then printf '%s\n' "$@"; fi
}
v1_depends() { sed -n 's/^Depends: //p' "$work/v1"; }
all_depends() { for file in "$work"/debs/*.deb; do dpkg-deb -f "$file" Depends; done; }
installed() { sed '/^Package:/a Status: install ok installed'; }

# The control fields of the last published v1 packages (https://os.ciorba.me/apt/, 1.0.0).
cat > v1 <<'END'
Package: ciorba-desktop
Version: 1.53
Architecture: all
Maintainer: x
Depends: gnome-shell, gnome-control-center, libglib2.0-bin, gir1.2-soup-3.0, ciorba-store
Recommends: ciorba-screensavers
Description: x

Package: ciorba-gusturi
Version: 1.33
Architecture: all
Maintainer: x
Depends: python3, python3-gi, gir1.2-adw-1
Description: x

Package: ciorba-release
Version: 1.0.0+28
Architecture: all
Maintainer: x
Depends: ciorba-desktop, ciorba-themes, ciorba-store, ciorba-gusturi, ciorba-tools, ca-certificates
Description: x

Package: ciorba-screensavers
Version: 1.16
Architecture: all
Maintainer: x
Depends: mpv
Description: x

Package: ciorba-store
Version: 1.32
Architecture: all
Maintainer: x
Depends: python3, python3-gi, gir1.2-adw-1, pkexec
Description: x

Package: ciorba-themes
Version: 1.40
Architecture: all
Maintainer: x
Depends: python3, yaru-theme-gtk, gnome-session-canberra
Description: x

Package: ciorba-tools
Version: 1.37
Architecture: all
Maintainer: x
Depends: ciorba-gusturi, python3, xdg-utils, gnome-shell-extension-gsconnect, mpv
Description: x

END

mkdir ubuntu
for name in $({ v1_depends; all_depends; } | externals); do
    extra=("Filename: ./$name.deb" "Size: 1" "SHA256: $(printf '%064d' 0)")
    stanza "$name" "${extra[@]}"
    echo
done > ubuntu/Packages
(cd ubuntu && apt-ftparchive release . > ../ubuntu-release)
gpg --batch --yes --digest-algo SHA256 --clearsign -o ubuntu/InRelease ubuntu-release
arch=arm64
echo "deb [arch=$arch signed-by=$work/test.asc] file:$work/ubuntu ./" >> repo.list
apt-get --error-on=any -o APT::Architecture=$arch update

simulate() {  # status file, plan file, apt-get arguments...
    local status=$1 plan=$2
    shift 2
    apt-get -o APT::Architecture=$arch -o Dir::State::status="$work/$status" -s "$@" > "$plan" 2>&1 ||
        { echo "apt-get $* failed for $status:" >&2; cat "$plan" >&2; exit 1; }
    ! grep '^Remv ' "$plan" || { echo "$plan removes packages:" >&2; cat "$plan" >&2; exit 1; }
}
planned() { grep -q "^Inst $2 " "$1" || { echo "$1: $2 missing" >&2; cat "$1" >&2; exit 1; }; }
not_planned() {
    local plan=$1 name
    shift
    for name; do
        ! grep "^Inst $name " "$plan" || { echo "$plan: must not install $name" >&2; cat "$plan" >&2; exit 1; }
    done
}
planned_count() {  # plan, pattern after "Inst ", how many
    test "$(grep -c "^Inst $2" "$1")" = "$3" || { echo "$1: expected $3 of '$2'" >&2; cat "$1" >&2; exit 1; }
}
status_of() {  # our packages of one edition as installed, plus everything they need
    local name
    for name in $(python3 -I "$repo/build/updates/packages.py" --components "$1"); do
        dpkg-deb -f debs/ciorba-"$name"_*.deb | installed
        echo
    done
    for name in $(for name in $(python3 -I "$repo/build/updates/packages.py" --components "$1"); do
        dpkg-deb -f debs/ciorba-"$name"_*.deb Depends; done | externals); do
        stanza "$name" | installed
        echo
    done
}
polonic_only=(ciorba-desktop-polonic xfce4-session xfwm4 thunar xcape)
bors_only=(ciorba-desktop ciorba-screensavers gnome-shell gnome-control-center gnome-shell-extension-gsconnect)

# A new Store alone upgrades alone.
status_of bors | sed '/^Package: ciorba-store$/,/^$/s/^Version: .*/Version: 2~1/' > status-store
simulate status-store plan-store dist-upgrade
planned plan-store ciorba-store
planned_count plan-store '' 1
echo 'ok: a new Store upgrades alone'

# A published v1 GNOME system: everything is upgraded, nothing removed, nothing of Polonic arrives.
{
    installed < v1
    for name in $(v1_depends | externals); do stanza "$name" | installed; echo; done
} > status-v1
simulate status-v1 plan-v1 dist-upgrade
while read -r name; do planned plan-v1 "$name"; done < <(sed -n 's/^Package: //p' v1)
not_planned plan-v1 "${polonic_only[@]}"
echo "ok: v1.0.0 system, dist-upgrade: $(grep -c '^Inst ciorba-' plan-v1) of our packages, none removed, no Polonic"

# The same from before the screensavers package existed: ciorba-desktop recommends it.
sed '/^Package: ciorba-screensavers$/,/^$/d; /^Recommends:/d' status-v1 > status-old
simulate status-old plan-old dist-upgrade
planned plan-old ciorba-screensavers
not_planned plan-old "${polonic_only[@]}"
echo 'ok: a system without the screensavers package gets it'

# Asking for one package of a v1 system must bring the other owners of the moved files along.
simulate status-v1 plan-one install ciorba-release
planned plan-one ciorba-desktop
planned plan-one ciorba-tools
echo 'ok: v1.0.0 system, install ciorba-release: desktop and tools come along'

# Polonic from nothing, in both orders, and its later upgrades: no Bors, no GNOME Shell.
: > status-empty
simulate status-empty plan-polonic install ciorba-release ciorba-desktop-polonic
simulate status-empty plan-polonic2 install ciorba-desktop-polonic ciorba-release
status_of polonic | sed '/^Package: ciorba-/,/^$/s/^Version: .*/Version: 2~1/' > status-polonic
simulate status-polonic plan-polonic3 dist-upgrade
for plan in plan-polonic plan-polonic2 plan-polonic3; do
    planned "$plan" ciorba-desktop-polonic
    planned "$plan" ciorba-release
    not_planned "$plan" "${bors_only[@]}"
done
echo 'ok: Polonic, installed in both orders and upgraded, without Bors or GNOME Shell'
# Without a chosen desktop, ciorba-release still means Bors.
simulate status-empty plan-release install ciorba-release
planned plan-release ciorba-desktop
not_planned plan-release ciorba-desktop-polonic
echo 'ok: ciorba-release alone means Bors'

# The second desktop, on top of either edition (what the installer does): only that desktop is added.
status_of bors > status-bors
simulate status-bors plan-add-polonic --no-install-recommends install ciorba-desktop-polonic
planned plan-add-polonic ciorba-desktop-polonic
planned_count plan-add-polonic ciorba- 1
status_of polonic > status-polonic
simulate status-polonic plan-add-bors --no-install-recommends install ciorba-desktop
planned plan-add-bors ciorba-desktop
planned_count plan-add-bors ciorba- 1
echo 'ok: each desktop can be added to the other edition, alone'

# --- moved files, with a real dpkg ---------------------------------------------------------------------
# apt may unpack the new packages in any order. Whatever comes first, the moved files must end up with
# their new owner. Only --unpack: maintainer scripts need a real system.
as_root=()
if [[ $(id -u) != 0 ]]; then
    command -v fakeroot >/dev/null || { echo 'install fakeroot' >&2; exit 1; }
    as_root=(fakeroot)
fi
rename=usr/lib/ciorba/rename-apps.py
langpatch=usr/lib/ciorba/langpatch.py
connect=usr/share/applications/os.ciorba.Connect.desktop
v1_deb() {  # component, version, files...
    local name=$1 version=$2 root=$work/v1-$1 file
    shift 2
    mkdir -p "$root/DEBIAN"
    for file; do mkdir -p "$root/${file%/*}"; echo v1 > "$root/$file"; done
    printf 'Package: ciorba-%s\nVersion: %s\nArchitecture: all\nMaintainer: x\nDescription: x\n' "$name" "$version" \
        > "$root/DEBIAN/control"
    dpkg-deb --root-owner-group --build "$root" "$work/v1-$name.deb" >/dev/null
}
v1_deb desktop 1.53 "$rename" "$langpatch"
v1_deb tools 1.37 "$connect"
v1_deb release 1.0.0+28 usr/lib/ciorba/rebrand.sh
in_root() { "${as_root[@]}" dpkg --force-not-root --root="$root" --log="$work/dpkg.log" "$@"; }
new_root() {
    root=$work/$1
    mkdir -p "$root"/var/lib/dpkg/{info,updates,triggers}
    touch "$root"/var/lib/dpkg/{status,available}
    in_root -i "$work"/v1-{desktop,tools,release}.deb >/dev/null
}
owned_by() {  # component, path
    test "$(dpkg-query --admindir="$root/var/lib/dpkg" -S "/$2")" = "ciorba-$1: /$2"
    test -s "$root/$2"
    ! grep -qx v1 "$root/$2"
}
n=0
for order in 'desktop tools release' 'release tools desktop' 'tools release desktop' 'release desktop tools'; do
    new_root "order-$((++n))"
    for name in $order; do
        # -B is what apt passes: deconfigure the old package that Breaks names.
        in_root -B --unpack debs/ciorba-"$name"_*.deb
    done
    owned_by release "$rename"
    owned_by release "$langpatch"
    owned_by desktop "$connect"
    echo "ok: dpkg moves the files (order: $order)"
done
# Without its Breaks the old desktop would stay configured with files it no longer has.
new_root breaks
if in_root --no-act --unpack debs/ciorba-release_*.deb 2>breaks.log; then
    echo 'ciorba-release does not break the v1 ciorba-desktop' >&2
    exit 1
fi
grep -qi break breaks.log
echo 'ok: ciorba-release breaks the v1 desktop'
# Both editions in one system, on top of each other.
in_root -B --unpack debs/*.deb
owned_by desktop usr/share/xsessions/bors-xorg.desktop
owned_by desktop-polonic usr/share/xsessions/polonic.desktop
echo 'ok: both desktops unpack together'

echo "Signed indexes, ${#components[@]} packages, upgrades and both editions verified."
