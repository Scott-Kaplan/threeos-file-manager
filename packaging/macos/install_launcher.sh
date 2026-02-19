#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="Dual Pane File Manager.app"
SRC_APP="$SCRIPT_DIR/$APP_NAME"
TARGET_DIR="$HOME/Applications"
TARGET_APP="$TARGET_DIR/$APP_NAME"

if [[ ! -d "$SRC_APP" ]]; then
    echo "Error: app bundle not found at: $SRC_APP"
    echo "Run this script from inside the extracted DualPaneFileManager-macOS folder."
    exit 1
fi

mkdir -p "$TARGET_DIR"
rm -rf "$TARGET_APP"
ditto "$SRC_APP" "$TARGET_APP"

# Best-effort remove quarantine for local launch convenience.
xattr -dr com.apple.quarantine "$TARGET_APP" >/dev/null 2>&1 || true

python3 - "$TARGET_APP" <<'PY'
import os
import plistlib
import sys
from pathlib import Path

app_path = Path(sys.argv[1]).resolve()
dock_plist = Path.home() / "Library/Preferences/com.apple.dock.plist"

if dock_plist.exists():
    with dock_plist.open("rb") as f:
        data = plistlib.load(f)
else:
    data = {}

apps = data.get("persistent-apps")
if not isinstance(apps, list):
    apps = []

app_url = f"file://{app_path}"

for item in apps:
    tile_data = item.get("tile-data", {}) if isinstance(item, dict) else {}
    file_data = tile_data.get("file-data", {}) if isinstance(tile_data, dict) else {}
    if file_data.get("_CFURLString") == app_url:
        break
else:
    apps.append(
        {
            "tile-data": {
                "file-data": {
                    "_CFURLString": app_url,
                    "_CFURLStringType": 15,
                }
            },
            "tile-type": "file-tile",
        }
    )

data["persistent-apps"] = apps
with dock_plist.open("wb") as f:
    plistlib.dump(data, f)
PY

killall Dock >/dev/null 2>&1 || true
open "$TARGET_APP"

echo "Installed: $TARGET_APP"
echo "Pinned to Dock: Dual Pane File Manager"
