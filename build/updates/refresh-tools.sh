#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# Carry forward the signed stable packages and replace just ciorba-tools.
set -euo pipefail

source build/config.env
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GNUPGHOME="$work/gnupg"
mkdir -m 700 "$GNUPGHOME"
mkdir "$work/previous" "$work/debs"

git fetch origin refs/heads/apt
export CIORBA_APT_BASE
CIORBA_APT_BASE=$(git rev-parse FETCH_HEAD)
git archive "$CIORBA_APT_BASE" dists pool | tar -xf - -C "$work/previous"
gpg --batch --import build/updates/archive.asc
gpg --batch --output "$work/Release" --decrypt "$work/previous/dists/stable/InRelease"
index=main/binary-amd64/Packages
digest=$(awk -v path="$index" '/^SHA256:/ {section=1; next} section && /^[^ ]/ {exit} section && $3==path {print $1}' "$work/Release")
printf '%s  %s\n' "$digest" "$work/previous/dists/stable/$index" | sha256sum --check

python3 -I build/updates/packages.py "$work" "$work/debs" "$OS_VERSION" "$OS_CODENAME" --component tools
for component in desktop gusturi release store themes tools screensavers; do
    read -r filename sha < <(awk -v name="ciorba-$component" '
        /^Package: / {selected=($2==name); file=""}
        selected && /^Filename: / {file=$2}
        selected && /^SHA256: / && file!="" {print file, $2; exit}
    ' "$work/previous/dists/stable/$index")
    [[ "$filename" == pool/main/ciorba-"$component"_*_all.deb ]]
    previous="$work/previous/$filename"
    printf '%s  %s\n' "$sha" "$previous" | sha256sum --check
    if [[ $component == tools ]]; then
        candidate=("$work/debs"/ciorba-tools_*_all.deb)
        dpkg --compare-versions "$(dpkg-deb -f "${candidate[0]}" Version)" gt "$(dpkg-deb -f "$previous" Version)"
    else
        cp "$previous" "$work/debs/"
    fi
done
bash build/updates/repository.sh "$work/debs" repository
bash build/updates/publish.sh
