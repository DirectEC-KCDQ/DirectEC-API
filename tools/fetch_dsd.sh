#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-DirectEC-Proprietary
# Copyright (c) 2026 Spetnaz971. All rights reserved.
set -euo pipefail
output=$1
cd "$(dirname "$0")/.."
gh release download tools --repo "$GITHUB_REPOSITORY" --pattern "$(jq -r .file dsd.json)" --output "$output"
echo "$(jq -r .sha256 dsd.json)  $output" | sha256sum --check --quiet
chmod +x "$output"
