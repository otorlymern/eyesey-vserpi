#!/usr/bin/env bash
set -euo pipefail

PLIST_SRC="/Users/augie/Projects/eyesy-dsk/eyesey_app/launchagent/com.eyesey.app.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/com.eyesey.app.plist"
LOG_DIR="$HOME/.eyesey/logs"

mkdir -p "$LOG_DIR"
cp "$PLIST_SRC" "$PLIST_DEST"

launchctl unload "$PLIST_DEST" >/dev/null 2>&1 || true
launchctl load -w "$PLIST_DEST"

echo "LaunchAgent installed and loaded: $PLIST_DEST"
