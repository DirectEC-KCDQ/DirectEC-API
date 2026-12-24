#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-DirectEC-Proprietary
# Copyright (c) 2026 Spetnaz971. All rights reserved.
set -euo pipefail
output=$1
tools=340b4c41f92610d914abbf3754ba2354856a580f
headers=fb1379425b16e58dcbdda7be0f8604a7f5cdce78

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fetch() {
    git init -q "$3"
    git -C "$3" fetch -q --depth 1 "https://github.com/KhronosGroup/$1" "$2"
    git -C "$3" checkout -q FETCH_HEAD
}
fetch SPIRV-Tools "$tools" "$work/tools"
fetch SPIRV-Headers "$headers" "$work/tools/external/spirv-headers"
cmake -S "$work/tools" -B "$work/build" -DCMAKE_BUILD_TYPE=Release -DSPIRV_SKIP_TESTS=ON
cmake --build "$work/build" --parallel --target spirv-val
cp "$work/build/tools/spirv-val" "$output"
