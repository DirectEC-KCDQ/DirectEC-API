#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-DirectEC-Proprietary
# Copyright (c) 2026 Spetnaz971. All rights reserved.
set -euo pipefail
dsd=$(realpath "$1")
zip=$(realpath "$2")
contributor=$3
cd "$(dirname "$0")/.."

git config user.name > /dev/null || git config user.name "github-actions[bot]"
git config user.email > /dev/null ||
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GIT_INDEX_FILE="$work/index"

for attempt in 1 2 3 4 5 6 7 8; do
    library="$work/library-$attempt"
    mkdir "$library"
    old=$(git ls-remote origin refs/heads/dsd | cut -f1)
    if [ -n "$old" ]; then
        git fetch -q --depth 1 origin "$old"
        git archive "$old" | tar -xf - -C "$library"
    fi
    report=$("$dsd" add "$zip" "$library" "$contributor")
    "$dsd" verify "$library" >&2
    rm -f "$GIT_INDEX_FILE"
    GIT_WORK_TREE="$library" git add -A -f .
    commit=$(git commit-tree "$(git write-tree)" -m "Shared shaders")
    if git push -q --force-with-lease="refs/heads/dsd:$old" origin "$commit:refs/heads/dsd"; then
        echo "$report"
        exit 0
    fi
    sleep $((attempt * 2))
done
echo "the branch dsd keeps changing" >&2
exit 1
