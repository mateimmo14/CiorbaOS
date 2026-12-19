#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
# Noble's Neovim 0.9 is too old for LazyVim. Stage a verified native build for Calamares.
set -euo pipefail
case "$1" in
    amd64) arch=x86_64; sha=c5729f72f4e1928b5a986237f6b9e0751471724734389c3d6110dab857a805a0 ;;
    arm64) arch=arm64; sha=2b7008f7f7dbf794b5d9e9a21422d629b4e46df98954b67eca1e0700c21f98b8 ;;
    *) exit 2 ;;
esac
out=${2:?destination}
mkdir -p "$out/starter"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fLsS --retry 3 "https://github.com/neovim/neovim/releases/download/v0.13.0/nvim-linux-$arch.tar.gz" -o "$tmp/editor"
echo "$sha  $tmp/editor" | sha256sum --check
tar -xzf "$tmp/editor" -C "$out" --strip-components=1 --no-same-owner
git init -q "$tmp/starter"
ref=803bc181d7c0d6d5eeba9274d9be49b287294d99
git -C "$tmp/starter" fetch -q --depth=1 https://github.com/LazyVim/starter.git "$ref"
git -C "$tmp/starter" archive "$ref" | tar -xf - -C "$out/starter"
test -s "$out/starter/init.lua"
test -x "$out/bin/nvim"

# Avoid a first-launch race between Mason and LazyVim's parser installer.
case "$1" in
    amd64) arch=x64; sha=7e2749220beb2aa6cfdde777b71539bd6dfbbcaf6ad5ecf5c2fe19eeeabb2c6e ;;
    arm64) arch=arm64; sha=e6f441fac912f570d5acb20102207d72ed7dd45ce4f14db6396e1a72efbbb1e5 ;;
esac
curl -fLsS --retry 3 "https://github.com/tree-sitter/tree-sitter/releases/download/v0.27.3/tree-sitter-linux-$arch.gz" -o "$tmp/parser.gz"
echo "$sha  $tmp/parser.gz" | sha256sum --check
gzip -dc "$tmp/parser.gz" > "$out/bin/tree-sitter"
chmod 755 "$out/bin/tree-sitter"
