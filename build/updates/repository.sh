#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# Sign exactly the architecture-independent packages produced by the amd64 build.
set -euo pipefail
shopt -s nullglob
debs=$(realpath "$1")
components=$(python3 -I "$(dirname "$(realpath "$0")")/packages.py" --components)
mkdir -p "$2"
cd "$2"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GNUPGHOME=$tmp
: "${CIORBA_APT_PRIVATE_KEY:?Configure the archive signing key in GitHub Actions}"
printf '%s\n' "$CIORBA_APT_PRIVATE_KEY" | gpg --batch --import
unset CIORBA_APT_PRIVATE_KEY
mkdir -p pool/main dists/stable
for component in $components; do
    files=("$debs"/ciorba-"$component"_*_all.deb)
    test "${#files[@]}" = 1
    file=${files[0]}
    test "$(dpkg-deb -f "$file" Package)" = "ciorba-$component"
    test "$(dpkg-deb -f "$file" Architecture)" = all
    if [[ $component == release ]]; then
        dpkg-deb -x "$file" "$tmp/release"
        gpg --batch --dearmor -o "$tmp/public.gpg" "$tmp/release/usr/share/keyrings/ciorba.asc"
    fi
    cp "$file" pool/main/
done
# Both clients use the same Architecture: all files.
dpkg-scanpackages --hash sha256 pool /dev/null > "$tmp/Packages"
test "$(grep -c '^Package: ciorba-' "$tmp/Packages")" = "$(wc -w <<<"$components")"
for arch in amd64 arm64; do
    dir=dists/stable/main/binary-$arch
    mkdir -p "$dir"
    cp "$tmp/Packages" "$dir/Packages"
    gzip -n9c "$dir/Packages" > "$dir/Packages.gz"
done
apt-ftparchive -o APT::FTPArchive::Release::Origin=CiorbaOS \
    -o APT::FTPArchive::Release::Label=CiorbaOS \
    -o APT::FTPArchive::Release::Codename=stable \
    -o APT::FTPArchive::Release::Suite=stable \
    -o APT::FTPArchive::Release::Components=main \
    -o APT::FTPArchive::Release::Architectures="amd64 arm64" \
    release dists/stable > "$tmp/Release"
cd dists/stable
cp "$tmp/Release" Release
gpg --batch --yes --digest-algo SHA256 --clearsign -o InRelease Release
gpg --batch --no-default-keyring --keyring "$tmp/public.gpg" --verify InRelease
