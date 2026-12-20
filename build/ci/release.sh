#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Publish the ISO in $1 (a directory with *.iso, *.iso.sha256, *.iso.manifest) as a GitHub release.
#
# Used by BOTH ISO workflows (amd64 and arm64). A push to the `deploy` branch starts both, so they
# must agree on one release without talking to each other:
#   * release for this commit already exists (the other arch got there first) -> attach to it;
#   * otherwise take the next patch number: v0.1.0, v0.1.1, v0.1.2, ... (major.minor come from
#     OS_VERSION in build/config.env) and create it with the commit message as title + description;
#   * the release jobs share a concurrency group, so only the creator notifies the mailing list.
# Needs: gh, GH_TOKEN, GITHUB_REPOSITORY, GITHUB_SHA, a checkout of that commit.
set -euo pipefail

DIR="${1:?usage: release.sh ASSET_DIR}"
REPO="${GITHUB_REPOSITORY:?}"
SHA="${GITHUB_SHA:?}"
# shellcheck source=build/config.env
OS_VERSION=$(sed -n 's/^OS_VERSION="\(.*\)"/\1/p' "$(dirname "$0")/../config.env")
MM="${OS_VERSION%.*}"   # 0.1.0 -> 0.1

TITLE=$(git log -1 --format=%s "$SHA")
# Commit trailers (Co-Authored-By, Claude-Session links, Signed-off-by) are bookkeeping, not release notes.
BODY=$(git log -1 --format=%b "$SHA" | sed -E '/^(Co-Authored-By|Claude-Session|Signed-off-by):/Id')

cd "$DIR"
ISO=$(ls ./*.iso | head -n1 | sed 's#^\./##')
ASSETS=("$ISO.sha256" "$ISO.manifest")
# GitHub allows at most 2 GiB per release asset: split bigger ISOs into parts.
if [ "$(stat -c %s "$ISO")" -gt $((1900 * 1024 * 1024)) ]; then
  split -b 1900M -d -a 2 "$ISO" "$ISO.part"
  rm "$ISO"
  ASSETS+=("$ISO".part*)
else
  ASSETS+=("$ISO")
fi

{
  [ -n "$BODY" ] && printf '%s\n\n' "$BODY"
  cat <<NOTES
---
CiorbaOS (Ubuntu 24.04 base, Bors Desktop, Ciorba Store, Calamares installer). Commit ${SHA:0:7}.
ISOs for each CPU type are attached as they finish building (amd64 = normal PCs, arm64 = ARM machines/VMs).

ISOs bigger than GitHub's 2 GiB asset limit are split into \`.partNN\` files. Join, then verify:
\`\`\`
cat ciorbaos-*-ARCH.iso.part* > ciorbaos-VERSION-ARCH.iso
sha256sum -c ciorbaos-VERSION-ARCH.iso.sha256
\`\`\`
Write it to a USB stick with balenaEtcher, Fedora Media Writer or \`dd\`. Early build: see the README for what is tested.
NOTES
} > notes.md

release_tag_for_sha() {
  gh api "repos/$REPO/releases?per_page=100" --paginate \
    --jq ".[] | select(.target_commitish == \"$SHA\") | .tag_name" | head -n1
}
next_tag() {
  # Count release tags AND bare git tags: a tag whose release was deleted would otherwise be picked
  # again, and `gh release create` would then silently reuse the old tag (pointing at an old commit).
  local max=-1 n
  while read -r t; do
    n="${t#v"$MM".}"
    [[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -gt "$max" ] && max="$n"
  done < <({ gh api "repos/$REPO/releases?per_page=100" --paginate --jq '.[].tag_name'
             gh api "repos/$REPO/git/matching-refs/tags/v$MM." --paginate --jq '.[].ref | ltrimstr("refs/tags/")'
           } 2>/dev/null | grep -E "^v${MM//./\\.}\.[0-9]+$" || true)
  echo "v${MM}.$((max + 1))"
}

for attempt in 1 2 3 4 5 6; do
  TAG=$(release_tag_for_sha || true)
  if [ -z "$TAG" ]; then
    TAG=$(next_tag)
    # The other architecture may have created the release while we were counting tags: look once more.
    EXISTING=$(release_tag_for_sha || true)
    if [ -n "$EXISTING" ]; then
      TAG="$EXISTING"
      echo "release $TAG for this commit appeared meanwhile; attaching"
      break
    fi
    echo "creating release $TAG ('$TITLE')"
    # gh uploads the initial files to a draft before publishing the release.
    if gh release create "$TAG" "${ASSETS[@]}" --repo "$REPO" --target "$SHA" --title "$TITLE" --notes-file notes.md; then
      echo "published: https://github.com/$REPO/releases/tag/$TAG"
      gh workflow run mailing-list-webhook.yml --repo "$REPO" -f "version=$TAG"
      exit 0
    fi
    echo "could not create $TAG (probably the other architecture just did); retrying"
    sleep $((attempt * 5))
    continue
  fi
  echo "release $TAG for this commit already exists; attaching"
  break
done
[ -n "${TAG:-}" ] || { echo "no release could be created or found" >&2; exit 1; }

gh release upload "$TAG" "${ASSETS[@]}" --repo "$REPO" --clobber
echo "published: https://github.com/$REPO/releases/tag/$TAG"
