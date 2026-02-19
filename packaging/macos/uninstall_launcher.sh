#!/usr/bin/env bash
set -euo pipefail

APP_NAME="Dual Pane File Manager.app"
TARGET_APP="$HOME/Applications/$APP_NAME"

if [[ -d "$TARGET_APP" ]]; then
    rm -rf "$TARGET_APP"
    echo "Removed: $TARGET_APP"
else
    echo "App not found at: $TARGET_APP"
fi

python3 - "$TARGET_APP" <<'PY'
import plistlib
import sys
from pathlib import Path

app_path = Path(sys.argv[1]).resolve()
app_url = f"file://{app_path}"
dock_plist = Path.home() / "Library/Preferences/com.apple.dock.plist"

if not dock_plist.exists():
    raise SystemExit(0)

with dock_plist.open("rb") as f:
    data = plistlib.load(f)

apps = data.get("persistent-apps")
if not isinstance(apps, list):
    raise SystemExit(0)

filtered = []
for item in apps:
    tile_data = item.get("tile-data", {}) if isinstance(item, dict) else {}
    file_data = tile_data.get("file-data", {}) if isinstance(tile_data, dict) else {}
    if file_data.get("_CFURLString") == app_url:
        continue
    filtered.append(item)

if len(filtered) != len(apps):
    data["persistent-apps"] = filtered
    with dock_plist.open("wb") as f:
        plistlib.dump(data, f)
PY

killall Dock >/dev/null 2>&1 || true

echo "Unpinned from Dock (if present)."
echo "Done."
