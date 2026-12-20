#!/usr/bin/env bash
# Ejecuta repomix dentro de Docker sin red (--network=none) con imagen fijada por digest.
set -euo pipefail
IMAGE="ghcr.io/yamadashy/repomix@sha256:136d5d58386b1f9190ba53e1dc4c0c00978e51c7dd5cc3fe3629602ea9bd6006"
exec docker run --rm --network=none --user "$(id -u):$(id -g)" -v "$PWD:/app" -w /app "$IMAGE" "$@"
