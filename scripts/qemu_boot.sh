#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SRC="${1:-$REPO_ROOT/examples/kernel/ring0_demo.nth}"
shift || true

exec python3 "$REPO_ROOT/tools/qemu_boot.py" "$SRC" "$@"
