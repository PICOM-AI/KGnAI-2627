#!/usr/bin/env bash
set -euo pipefail
LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
docker info >/dev/null
if ! docker image inspect turtlebot4:x11 >/dev/null 2>&1; then
  echo "Build the Hand-on 01 image first." >&2
  exit 1
fi
docker build -t turtlebot4:foundations "$LAB_DIR"
