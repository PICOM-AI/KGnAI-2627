#!/usr/bin/env bash
# Run this script from Ubuntu on WSL 2 with Docker Desktop WSL integration enabled.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$SCRIPT_DIR/../macos/_run_vnc_simulator.sh" headless "$@"
