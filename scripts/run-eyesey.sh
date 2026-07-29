#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="$ROOT_DIR/eyesey_app"
VENV_DIR="$APP_DIR/.venv"
MODE_DIR_DEFAULT="$ROOT_DIR/EYESY_Modes_Pygame-master"

MODE_DIR="${1:-$MODE_DIR_DEFAULT}"

# shellcheck disable=SC1090
source "$VENV_DIR/bin/activate"
cd "$APP_DIR"
python -m eyesey --modes "$MODE_DIR"
