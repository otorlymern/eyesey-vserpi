#!/usr/bin/env bash
set -euo pipefail

PLIST_DEST="$HOME/Library/LaunchAgents/com.eyesey.app.plist"

if [ -f "$PLIST_DEST" ]; then
  launchctl unload "$PLIST_DEST" >/dev/null 2>&1 || true
  rm -f "$PLIST_DEST"
  echo "LaunchAgent removed: $PLIST_DEST"
else
  echo "LaunchAgent not found: $PLIST_DEST"
fi
