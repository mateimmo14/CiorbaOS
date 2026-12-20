#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# No host package state changes. Use an ephemeral test signer and a local file: archive.
set -euo pipefail
. ./build/config.env
art=$(realpath "${1:?pass the rendered artwork root}")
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
    for name in desktop store themes gusturi tools release screensavers; do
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
# Simulate a previous install, keeping external dependencies fixed. The Noble
# solver check separately validates that those dependencies are available.
for file in debs/*.deb; do
    dpkg-deb -f "$file" | sed -e '/^Package:/a Status: install ok installed' \
        -e '/^Package: ciorba-store$/,$s/^Version: .*/Version: 0.1/' >>status
    echo >>status
done
for name in $(for file in debs/*.deb; do dpkg-deb -f "$file" Depends; done | tr -d , | sort -u | xargs -n1 | grep -v '^ciorba-' | sort -u); do
    printf 'Package: %s\nStatus: install ok installed\nArchitecture: all\nVersion: 1\nDescription: fixture\n\n' "$name" >> status
done
apt-get -o APT::Architecture=arm64 -s dist-upgrade >plan
grep '^Inst ciorba-store ' plan
test "$(grep -c '^Inst ' plan)" = 1
# Simulate an upgraded v0.7 system where ciorba-screensavers was not installed yet.
: > status-upgrade
for file in debs/*.deb; do
    pkg=$(dpkg-deb -f "$file" Package)
    [[ $pkg == ciorba-screensavers ]] && continue
    dpkg-deb -f "$file" | sed -e '/^Package:/a Status: install ok installed' \
        -e '/^Recommends:/d' \
        -e '/^Package: ciorba-desktop$/,$s/^Version: .*/Version: 1.0/' >>status-upgrade
    echo >>status-upgrade
done
for name in $(for file in debs/*.deb; do dpkg-deb -f "$file" Depends; done | tr -d , | sort -u | xargs -n1 | grep -v '^ciorba-' | sort -u); do
    printf 'Package: %s\nStatus: install ok installed\nArchitecture: all\nVersion: 1\nDescription: fixture\n\n' "$name" >> status-upgrade
done
apt-get -o APT::Architecture=arm64 -o Dir::State::status="$work/status-upgrade" -s dist-upgrade >plan-screensavers
grep '^Inst ciorba-desktop ' plan-screensavers
grep '^Inst ciorba-screensavers ' plan-screensavers
echo 'Both signed indexes and all seven packages verified.'
