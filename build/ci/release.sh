#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# Publish every ISO in $1 (a directory with *.iso, *.iso.sha256, *.iso.manifest) as one GitHub release.
#
# Used by BOTH ISO workflows (amd64 and arm64), once each, with the ISOs of both desktop editions. A push to the `deploy` branch starts both, so they
# must agree on one release without talking to each other:
#   * release for this commit already exists (the other arch got there first) -> attach to it, and add
#     the joining instructions of our own split ISOs to its notes;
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
MM="${OS_VERSION%.*}"   # 2.0.0 -> 2.0, so the first release is v2.0.0
SPLIT_BYTES="${SPLIT_BYTES:-$((1900 * 1024 * 1024))}"   # only the test sets it
CONFIG="$(cd "$(dirname "$0")/.." && pwd)/config.env"
# shellcheck source=build/config.env
iso_name() { (DESKTOP="$1" ARCH="$2"; . "$CONFIG"; echo "$ISO_NAME"); }

TITLE=$(git log -1 --format=%s "$SHA")
# Commit trailers (Co-Authored-By, Claude-Session links, Signed-off-by) are bookkeeping, not release notes.
BODY=$(git log -1 --format=%b "$SHA" | sed -E '/^(Co-Authored-By|Claude-Session|Signed-off-by):/Id')

BORS_AMD64=$(iso_name bors amd64); POLONIC_AMD64=$(iso_name polonic amd64)
BORS_ARM64=$(iso_name bors arm64); POLONIC_ARM64=$(iso_name polonic arm64)

cd "$DIR"
ASSETS=()
SPLIT=()   # names of the ISOs that were split
# GitHub allows at most 2 GiB per release asset: split bigger ISOs into parts, each ISO on its own.
for ISO in *.iso; do
  [ -f "$ISO" ] || { echo "no ISO in $DIR" >&2; exit 1; }
  for f in "$ISO.sha256" "$ISO.manifest"; do
    [ -f "$f" ] || { echo "missing $f" >&2; exit 1; }
    ASSETS+=("$f")
  done
  if [ "$(wc -c < "$ISO")" -gt "$SPLIT_BYTES" ]; then
    split -b "$SPLIT_BYTES" -d -a 2 "$ISO" "$ISO.part"
    rm "$ISO"
    ASSETS+=("$ISO".part*)
    SPLIT+=("$ISO")
  else
    ASSETS+=("$ISO")
  fi
done

# How to join one split ISO, with the exact part names: a wider pattern would mix the two editions.
join_hint() {
  local parts=("$1".part*) plus
  plus=$(IFS=+; echo "${parts[*]}")
  cat <<HINT

**\`$1\`** este împărțit în ${#parts[@]} părți, pentru că GitHub nu primește fișiere mai mari de 2 GiB. Descarcă toate părțile în același dosar, apoi unește-le.

Linux sau macOS:
\`\`\`
cat ${parts[*]} > $1
\`\`\`
Windows (Command Prompt):
\`\`\`
copy /b $plus $1
\`\`\`
HINT
}

{
  [ -z "$BODY" ] || printf '%s\n\n' "$BODY"
  cat <<NOTES
---
### Ce fișier descarc?

| Calculatorul tău | Fișierul | Desktopul |
|---|---|---|
| PC sau laptop obișnuit (Intel sau AMD) | \`$BORS_AMD64\` | Bors Desktop |
| PC sau laptop vechi ori mai slab (Intel sau AMD, pe 64 de biți) | \`$POLONIC_AMD64\` | Polonic Desktop |
| Calculator sau mașină virtuală ARM, de exemplu pe un Mac cu procesor Apple | \`$BORS_ARM64\` | Bors Desktop |
| Calculator ARM mai slab sau mașină virtuală cu puțină memorie | \`$POLONIC_ARM64\` | Polonic Desktop |

Dacă nu știi ce să alegi, ia primul fișier. Calculatoarele pe 32 de biți nu sunt suportate. Fișierele amd64 și arm64 se construiesc separat, așa că unele pot apărea puțin mai târziu.

Scrie fișierul \`.iso\` pe un stick USB cu balenaEtcher, Fedora Media Writer sau \`dd\`. Ca să verifici descărcarea pe Linux, pune lângă el fișierul \`.sha256\` și rulează \`sha256sum -c NUME.iso.sha256\`.

Bazat pe Ubuntu 24.04, commit ${SHA:0:7}. În README scrie ce a fost testat.
NOTES
  for ISO in ${SPLIT[@]+"${SPLIT[@]}"}; do join_hint "$ISO"; done
} > notes.md

# Both helpers fail when GitHub does not answer. "I could not ask" must not look like "there is none":
# that would make a second release for this commit, or take a tag that is already used.
release_tag_for_sha() {
  local tags
  tags=$(gh api "repos/$REPO/releases?per_page=100" --paginate \
    --jq ".[] | select(.target_commitish == \"$SHA\") | .tag_name") || return 1
  head -n1 <<<"$tags"
}
next_tag() {
  # Count release tags AND bare git tags: a tag whose release was deleted would otherwise be picked
  # again, and `gh release create` would then silently reuse the old tag (pointing at an old commit).
  local max=-1 n t releases refs
  releases=$(gh api "repos/$REPO/releases?per_page=100" --paginate --jq '.[].tag_name') || return 1
  refs=$(gh api "repos/$REPO/git/matching-refs/tags/v$MM." --paginate --jq '.[].ref | ltrimstr("refs/tags/")') || return 1
  while read -r t; do
    [[ "$t" == "v$MM."* ]] || continue
    n="${t#v"$MM".}"
    if [[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -gt "$max" ]; then max="$n"; fi
  done <<<"$releases"$'\n'"$refs"
  echo "v${MM}.$((max + 1))"
}

FOUND=""
for attempt in 1 2 3 4 5 6; do
  # The second look is for the other architecture creating the release while we were counting tags.
  if FOUND=$(release_tag_for_sha) && [ -z "$FOUND" ] && TAG=$(next_tag) && FOUND=$(release_tag_for_sha) && [ -z "$FOUND" ]; then
    echo "creating release $TAG ('$TITLE')"
    # gh uploads the initial files to a draft before publishing the release.
    if gh release create "$TAG" "${ASSETS[@]}" --repo "$REPO" --target "$SHA" --title "$TITLE" --notes-file notes.md; then
      echo "published: https://github.com/$REPO/releases/tag/$TAG"
      gh workflow run mailing-list-webhook.yml --repo "$REPO" -f "version=$TAG"
      exit 0
    fi
    echo "could not create $TAG (probably the other architecture just did); retrying"
  elif [ -n "$FOUND" ]; then
    break
  else
    echo "GitHub did not answer; retrying"
  fi
  sleep $((attempt * ${RETRY_SECONDS:-5}))
done
[ -n "$FOUND" ] || { echo "no release could be created or found" >&2; exit 1; }

echo "release $FOUND for this commit already exists; attaching"
gh release upload "$FOUND" "${ASSETS[@]}" --repo "$REPO" --clobber
# The other workflow wrote the notes and cannot know which of our ISOs were split.
if [ "${#SPLIT[@]}" -gt 0 ]; then
  gh release view "$FOUND" --repo "$REPO" --json body --jq .body > notes.md
  ADDED=""
  for ISO in "${SPLIT[@]}"; do
    # a re-run of this job must not add it twice
    grep -Fq "cat $ISO.part00 " notes.md || { join_hint "$ISO" >> notes.md; ADDED=1; }
  done
  [ -z "$ADDED" ] || gh release edit "$FOUND" --repo "$REPO" --notes-file notes.md
fi
echo "published: https://github.com/$REPO/releases/tag/$FOUND"
