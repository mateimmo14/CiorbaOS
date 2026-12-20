#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# No checkout of the apt data branch, no force push. Old pool URLs remain valid.
set -euo pipefail
if [[ -n ${CIORBA_APT_BASE:-} ]]; then
    test "$GITHUB_REF" = refs/heads/main
else
    test "$GITHUB_REF" = refs/heads/deploy
fi
test "$(git ls-remote origin "$GITHUB_REF" | cut -f1)" = "$GITHUB_SHA"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GIT_INDEX_FILE="$work/index"
parents=()
remote=$(git ls-remote origin refs/heads/apt)
if [[ -n "$remote" ]]; then
    git fetch --no-tags --depth=1 origin refs/heads/apt
    base=$(git rev-parse FETCH_HEAD)
    test -z "${CIORBA_APT_BASE:-}" || test "$base" = "$CIORBA_APT_BASE"
    parents=(-p "$base")
    git read-tree FETCH_HEAD
else
    test -z "${CIORBA_APT_BASE:-}"
fi
# The index starts with the previous pool. Replace the signed indexes and add new packages.
git --work-tree="$PWD/repository" add -f --ignore-removal -- dists pool
tree=$(git write-tree)
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
commit=$(git commit-tree "$tree" "${parents[@]}" -m "Publish stable packages for $GITHUB_SHA")
git push origin "$commit:refs/heads/apt"
gh workflow run static.yml --ref main
