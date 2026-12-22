#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: 2026 mateimmo14
# build/ci/release.sh against a fake `gh`: two editions, one ISO over the split limit, both workflows
# attaching to one release, tag numbers, GitHub not answering. No network. Needs git and jq.
#   bash tests/release-test.sh
# shellcheck disable=SC2016  # the backticks are Markdown
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }
has() { grep -Fq -- "$2" "$1" || { cat "$1" >&2; fail "$1 lacks: $2"; }; }
lacks() { ! grep -Fq -- "$2" "$1" || { cat "$1" >&2; fail "$1 must not have: $2"; }; }

# --- fake gh: releases in $STATE/releases.json, files in $STATE/files/TAG, bare tags in $STATE/tags --------
mkdir "$work/bin"
cat > "$work/bin/gh" <<'GH'
#!/usr/bin/env bash
set -euo pipefail
db=$STATE/releases.json
echo "$*" >> "$STATE/log"
save() { jq "$@" "$db" > "$db.new"; mv "$db.new" "$db"; }
# the first $STATE/down calls fail, as when GitHub does not answer
down=$(cat "$STATE/down")
if [ "$down" -gt 0 ]; then echo $((down - 1)) > "$STATE/down"; echo 'HTTP 502' >&2; exit 1; fi
verb="$1 ${2%%\?*}"; shift 2
tag="" jq="" target="" title="" notes="" files=()
[[ $verb == api* ]] || { tag=$1; shift; }
while (($#)); do
  case "$1" in
    --jq) jq=$2; shift 2 ;;
    --target) target=$2; shift 2 ;;
    --title) title=$2; shift 2 ;;
    --notes-file) notes=$2; shift 2 ;;
    --repo|--json|-f) shift 2 ;;
    --paginate|--clobber) shift ;;
    -*) echo "fake gh: unknown option $1" >&2; exit 2 ;;
    *) files+=("$1"); shift ;;
  esac
done
exists() { jq -e --arg t "$tag" 'any(.[]; .tag_name == $t)' "$db" >/dev/null; }
case "$verb" in
  "api repos/o/r/releases") jq -r "$jq" "$db" ;;
  "api repos/o/r/git/matching-refs/tags/v2.0.")
    { jq -r '.[].tag_name' "$db"; cat "$STATE/tags"; } | jq -Rn '[inputs | {ref: ("refs/tags/" + .)}]' | jq -r "$jq" ;;
  "release create")
    if [ -e "$STATE/race" ]; then    # the other workflow wins between our look and our create
      rm "$STATE/race"
      save --arg t "$tag" --arg s "$target" '. + [{tag_name: $t, target_commitish: $s, name: "theirs", body: "theirs"}]'
      mkdir -p "$STATE/files/$tag"
    fi
    ! exists || { echo 'already_exists' >&2; exit 1; }
    mkdir -p "$STATE/files/$tag"
    cp "${files[@]}" "$STATE/files/$tag/"
    save --arg t "$tag" --arg s "$target" --arg n "$title" --rawfile b "$notes" \
      '. + [{tag_name: $t, target_commitish: $s, name: $n, body: $b}]' ;;
  "release upload") exists; cp "${files[@]}" "$STATE/files/$tag/" ;;
  "release view") jq --arg t "$tag" '.[] | select(.tag_name == $t)' "$db" | jq -r "$jq" ;;
  "release edit") exists; save --arg t "$tag" --rawfile b "$notes" 'map(if .tag_name == $t then .body = $b else . end)' ;;
  "workflow run") [ "$tag" = mailing-list-webhook.yml ] ;;
  *) echo "fake gh: unknown call $verb" >&2; exit 2 ;;
esac
GH
chmod +x "$work/bin/gh"

# --- a small repository with the real script and config --------------------------------------------------------
src=$work/src
mkdir -p "$src/build/ci"
cp "$repo/build/ci/release.sh" "$src/build/ci/"
sed 's/^OS_VERSION=.*/OS_VERSION="2.0.0"/' "$repo/build/config.env" > "$src/build/config.env"
git init -q "$src"
commit() {
  git -C "$src" -c user.name=t -c user.email=t@example.invalid -c commit.gpgsign=false commit -q --allow-empty \
    -m 'CiorbaOS 2.0 „Perișoare”' -m 'Două ediții.' -m 'Co-Authored-By: Somebody <s@example.invalid>'
  SHA=$(git -C "$src" rev-parse HEAD)
}
new_state() {
  export STATE=$work/state-$1
  mkdir -p "$STATE/files"
  echo '[]' > "$STATE/releases.json"
  echo 0 > "$STATE/down"
  : > "$STATE/tags"
  : > "$STATE/log"
  commit
}
LIMIT=100000
make_out() {  # arch: Bors is over the limit (three parts), Polonic is not
  out=$work/out-$1
  rm -rf "$out"
  mkdir "$out"
  head -c 250000 /dev/urandom > "$out/ciorbaos-2.0.0-$1.iso"
  head -c "$LIMIT" /dev/urandom > "$out/ciorbaos-polonic-2.0.0-$1.iso"
  local f
  for f in ciorbaos-2.0.0-"$1".iso ciorbaos-polonic-2.0.0-"$1".iso; do
    (cd "$out" && python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest()+"  "+sys.argv[1])' "$f" > "$f.sha256")
    echo manifest > "$out/$f.manifest"
  done
}
release() {  # arch
  (cd "$src" && PATH="$work/bin:$PATH" GITHUB_REPOSITORY=o/r GITHUB_SHA=$SHA SPLIT_BYTES=$LIMIT RETRY_SECONDS=0 \
    bash build/ci/release.sh "$work/out-$1") > "$work/release.log" 2>&1
}
tags() { jq -r '[.[].tag_name] | join(" ")' "$STATE/releases.json"; }
body() { jq -r --arg t "$1" '.[] | select(.tag_name == $t) | .body' "$STATE/releases.json" > "$work/body"; }
mails() { grep -c '^workflow run mailing-list-webhook.yml' "$STATE/log" || true; }
want_files() {  # arch...: what one release must hold
  local arch p
  for arch; do
    for p in ciorbaos-2.0.0-"$arch".iso{.sha256,.manifest,.part00,.part01,.part02} ciorbaos-polonic-2.0.0-"$arch".iso{,.sha256,.manifest}; do
      echo "$p"
    done
  done | LC_ALL=C sort
}
same_files() { diff <(want_files "${@:2}") <(LC_ALL=C ls "$STATE/files/$1" | LC_ALL=C sort) || fail "files of $1"; }

# 1. The first workflow creates v2.0.0 with both editions.
new_state normal
make_out amd64
make_out arm64
release amd64 || { cat "$work/release.log"; fail 'first release'; }
[ "$(tags)" = v2.0.0 ] || fail "tag: $(tags)"
[ "$(mails)" = 1 ] || fail 'one mailing expected'
same_files v2.0.0 amd64
body v2.0.0
has "$work/body" 'Două ediții.'
lacks "$work/body" Co-Authored-By
for name in ciorbaos{,-polonic}-2.0.0-{amd64,arm64}.iso; do has "$work/body" "| \`$name\` |"; done
grep -Fq '| Polonic Desktop |' "$work/body" || fail 'Polonic row'
! grep -Eiq 'xfce|[şţ]' "$work/body" || fail 'wording'
has "$work/body" 'cat ciorbaos-2.0.0-amd64.iso.part00 ciorbaos-2.0.0-amd64.iso.part01 ciorbaos-2.0.0-amd64.iso.part02 > ciorbaos-2.0.0-amd64.iso'
has "$work/body" 'copy /b ciorbaos-2.0.0-amd64.iso.part00+ciorbaos-2.0.0-amd64.iso.part01+ciorbaos-2.0.0-amd64.iso.part02 ciorbaos-2.0.0-amd64.iso'
lacks "$work/body" 'polonic-2.0.0-amd64.iso.part'
lacks "$work/body" 'arm64.iso.part'

# 2. The second workflow attaches to it, adds its own joining lines and mails nobody.
release arm64 || { cat "$work/release.log"; fail 'second workflow'; }
[ "$(tags)" = v2.0.0 ] || fail "tags after attaching: $(tags)"
[ "$(mails)" = 1 ] || fail 'the second workflow must not mail'
same_files v2.0.0 amd64 arm64
body v2.0.0
has "$work/body" 'cat ciorbaos-2.0.0-amd64.iso.part00 '
has "$work/body" 'cat ciorbaos-2.0.0-arm64.iso.part00 ciorbaos-2.0.0-arm64.iso.part01 ciorbaos-2.0.0-arm64.iso.part02 > ciorbaos-2.0.0-arm64.iso'

# 3. A re-run changes nothing in the notes.
cp "$work/body" "$work/before"
make_out arm64
release arm64 || fail 're-run'
body v2.0.0
cmp "$work/before" "$work/body"
[ "$(mails)" = 1 ] && [ "$(tags)" = v2.0.0 ] || fail 're-run must not release again'

# 4. The printed command really gives the ISO back.
(cd "$STATE/files/v2.0.0" && eval "$(grep '^cat .*arm64' "$work/body")" && shasum=$(cut -d' ' -f1 ciorbaos-2.0.0-arm64.iso.sha256) &&
  [ "$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' ciorbaos-2.0.0-arm64.iso)" = "$shasum" ]) \
  || fail 'joined ISO differs'

# 5. The next commit takes the next number; a bare git tag also counts; other versions do not.
commit
printf 'v2.0.4\nv2.0.x\n' > "$STATE/tags"
make_out amd64
release amd64 || fail 'second release'
[ "$(tags)" = 'v2.0.0 v2.0.5' ] || fail "next tag: $(tags)"

# 6. The other workflow creates the release at the last moment: attach, no second release, no mail from us.
new_state race
make_out arm64
touch "$STATE/race"
release arm64 || { cat "$work/release.log"; fail 'race'; }
[ "$(tags)" = v2.0.0 ] && [ "$(mails)" = 0 ] || fail 'race: one release, no mail from the loser'
same_files v2.0.0 arm64
body v2.0.0
has "$work/body" theirs
has "$work/body" 'cat ciorbaos-2.0.0-arm64.iso.part00 '

# 7. GitHub fails while the release exists: ask again, do not create another one.
new_state outage
make_out amd64
make_out arm64
release amd64 || fail 'outage: first'
echo 2 > "$STATE/down"
release arm64 || { cat "$work/release.log"; fail 'outage: second'; }
[ "$(tags)" = v2.0.0 ] && [ "$(mails)" = 1 ] || fail 'outage: one release, one mail'

# 8. GitHub stays away, or an ISO has no checksum: fail and publish nothing.
new_state dead
make_out amd64
echo 99 > "$STATE/down"
! release amd64 || fail 'must fail without GitHub'
[ "$(tags)" = '' ] || fail 'nothing may be published'
echo 0 > "$STATE/down"
make_out amd64
rm "$work/out-amd64/ciorbaos-polonic-2.0.0-amd64.iso.sha256"
! release amd64 || fail 'must fail without a checksum'
[ "$(tags)" = '' ] || fail 'nothing may be published without a checksum'

echo 'Release checks passed'
