#!/usr/bin/env bash
# SPDX-License-Identifier: PolyForm-Strict-1.0.0
set -eu
if [[ -n "${CIORBA_APT_PUBLIC_KEY:-}" ]]; then
    printf '%s\n' "$CIORBA_APT_PUBLIC_KEY" > build/updates/archive.asc
    gpg --batch --show-keys build/updates/archive.asc
elif [[ "$GITHUB_REF" == refs/heads/deploy || "${RELEASE:-}" == true ]]; then
    echo "::error::Set CIORBA_APT_PUBLIC_KEY before publishing an ISO."
    exit 1
fi
