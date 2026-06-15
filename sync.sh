#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
python3 -m bookstack_sync.cli "$@"
