#!/usr/bin/env bash
set -euo pipefail
LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMMAND="${1:?Pass scan, transform, goal, or evidence}"
shift
mkdir -p "$LAB_DIR/outputs"
NETWORK=none
PID_MODE=""
if [[ "$COMMAND" != evidence ]]; then
  if [[ "$(docker inspect -f '{{.State.Running}}' turtlebot4_sim 2>/dev/null || true)" != true ]]; then
    echo "Start the Hand-on 01 simulator first." >&2
    exit 1
  fi
  NETWORK=container:turtlebot4_sim
  PID_MODE=container:turtlebot4_sim
fi
case "$COMMAND" in
  scan|transform)
    rm -f "$LAB_DIR/outputs/scan.json" "$LAB_DIR/outputs/source-scan.json" "$LAB_DIR/outputs/transform.json"
    ;;
  goal) rm -f "$LAB_DIR/outputs/navigation.json" ;;
  evidence) ;;
  *) echo "Unknown exercise: $COMMAND" >&2; exit 2 ;;
esac
CONTAINER="$(docker create --network "$NETWORK" --pid "$PID_MODE" -e FASTRTPS_DEFAULT_PROFILES_FILE=/lab/config/fastdds.xml -e RMW_IMPLEMENTATION=rmw_fastrtps_cpp -w /lab \
  turtlebot4:foundations python3 scripts/container/lab.py "$COMMAND" "$@")"
cleanup() {
  docker cp "$CONTAINER:/lab/outputs/." "$LAB_DIR/outputs/" 2>/dev/null || true
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM
docker cp "$LAB_DIR/." "$CONTAINER:/lab"
docker start -a "$CONTAINER"
exit "$(docker inspect -f '{{.State.ExitCode}}' "$CONTAINER")"
