#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# Carry forward the signed stable packages and replace one component.
set -euo pipefail

component_to_update=${1:?Specify tools or desktop}
case "$component_to_update" in
    tools|desktop) ;;
    *) exit 2 ;;
esac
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

components=$(python3 -I build/updates/packages.py --components)
# Before the first full v2 release the archive has the old split. Replacing one package would publish half of it.
for component in $components; do
    if ! grep -Fqx "Package: ciorba-$component" "$work/previous/dists/stable/$index"; then
        echo "ciorba-$component is not in the published archive: run a full v2 release first." >&2
        exit 1
    fi
done
for component in $components; do
    read -r filename sha < <(awk -v name="ciorba-$component" '
        /^Package: / {selected=($2==name); file=""}
        selected && /^Filename: / {file=$2}
        selected && /^SHA256: / && file!="" {print file, $2; exit}
    ' "$work/previous/dists/stable/$index")
    [[ "$filename" == pool/main/ciorba-"$component"_*_all.deb ]]
    previous="$work/previous/$filename"
    printf '%s  %s\n' "$sha" "$previous" | sha256sum --check
    if [[ $component == "$component_to_update" ]]; then
        previous_version=$(dpkg-deb -f "$previous" Version)
        if [[ $component == desktop ]]; then
            # This update keeps the existing generated Bors menu artwork.
            icon=usr/share/gnome-shell/extensions/bors-shell@ciorba.os/icons/bors-symbolic.svg
            mkdir -p "$work/art/${icon%/*}"
            dpkg-deb --fsys-tarfile "$previous" | tar -xOf - "./$icon" > "$work/art/$icon"
            test -s "$work/art/$icon"
        fi
    else
        cp "$previous" "$work/debs/"
    fi
done
python3 -I build/updates/packages.py "$work/art" "$work/debs" "$OS_VERSION" "$OS_CODENAME" --component "$component_to_update"
candidate=("$work/debs"/ciorba-"$component_to_update"_*_all.deb)
dpkg --compare-versions "$(dpkg-deb -f "${candidate[0]}" Version)" gt "$previous_version"
bash build/updates/repository.sh "$work/debs" repository
bash build/updates/publish.sh
