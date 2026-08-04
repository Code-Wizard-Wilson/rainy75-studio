#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

IMAGE="rainy75-zmk-builder:ubuntu-arm64"
LAYOUT="${LAYOUT:-ansi}"
DOCKER_CONFIG_DIR="/tmp/rainy75-docker-config"

case "$LAYOUT" in
  ansi|iso) ;;
  *) echo "LAYOUT must be ansi or iso" >&2; exit 2 ;;
esac

if ! DOCKER_CONFIG="$DOCKER_CONFIG_DIR" docker info >/dev/null 2>&1; then
  echo "Docker is not running." >&2
  exit 1
fi

if ! DOCKER_CONFIG="$DOCKER_CONFIG_DIR" docker image inspect "$IMAGE" >/dev/null 2>&1; then
  DOCKER_CONFIG="$DOCKER_CONFIG_DIR" docker build \
    --platform linux/arm64 \
    -t "$IMAGE" \
    -f Dockerfile.builder .
fi

DOCKER_CONFIG="$DOCKER_CONFIG_DIR" docker run --rm --platform linux/arm64 \
  -e LAYOUT="$LAYOUT" \
  -v "$PWD:/work" \
  -w /work \
  "$IMAGE" bash /work/scripts/container-build.sh
