#!/usr/bin/env bash
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
    echo "Run this script with: bash install_launcher.sh"
    return 1
fi

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$SCRIPT_DIR"
APP_BIN="$APP_DIR/ThreeOSFileManager"
PNG_ICON="$APP_DIR/icon.png"
ICO_ICON="$APP_DIR/icon.ico"

if [[ ! -x "$APP_BIN" ]]; then
    echo "Error: executable not found at: $APP_BIN"
    echo "Run this script from inside the extracted ThreeOSFileManager folder."
    exit 1
fi

if ! command -v ldconfig >/dev/null 2>&1 || ! ldconfig -p 2>/dev/null | grep -F 'libxcb-cursor.so.0' >/dev/null; then
    echo "Error: Qt's X11 backend requires the libxcb-cursor0 runtime package."
    echo "Install it with: sudo apt install libxcb-cursor0"
    exit 1
fi

ICON_PATH="$PNG_ICON"
if [[ ! -f "$ICON_PATH" ]]; then
    ALT_PNG="$APP_DIR/_internal/icon.png"
    if [[ -f "$ALT_PNG" ]]; then
        ICON_PATH="$ALT_PNG"
    elif [[ -f "$ICO_ICON" ]]; then
        ICON_PATH="$ICO_ICON"
    elif [[ -f "$APP_DIR/_internal/icon.ico" ]]; then
        ICON_PATH="$APP_DIR/_internal/icon.ico"
    else
        echo "Error: icon not found in app bundle"
        exit 1
    fi
fi

mkdir -p "$HOME/.local/share/applications"
mkdir -p "$HOME/.local/share/icons/hicolor/256x256/apps"

DESKTOP_FILE="$HOME/.local/share/applications/ThreeOSFileManager.desktop"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=ThreeOS File Manager
Comment=Fast side-by-side file browsing
Exec=$APP_BIN
Path=$APP_DIR
Icon=$ICON_PATH
Terminal=false
Categories=Utility;FileManager;
StartupNotify=true
EOF
chmod +x "$DESKTOP_FILE"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
fi

# pin_to_mate_panel() {
#     command -v gsettings >/dev/null 2>&1 || return 1
#
#     if ! gsettings writable org.mate.panel object-id-list >/dev/null 2>&1; then
#         return 1
#     fi
#
#     local object_id="threeosfm"
#     local object_path="/org/mate/panel/objects/${object_id}/"
#     local existing
#     existing="$(gsettings get org.mate.panel object-id-list 2>/dev/null || true)"
#     [[ -n "$existing" ]] || return 1
#
#     if ! python3 - <<'PY' "$existing" "$object_id" >/tmp/dpfm-panel-list.txt
# import ast
# import sys
# raw = sys.argv[1]
# object_id = sys.argv[2]
# try:
#     items = ast.literal_eval(raw)
# except Exception:
#     print(raw)
#     raise SystemExit(1)
# if object_id not in items:
#     items.append(object_id)
# print(str(items))
# PY
#     then
#         return 1
#     fi
#
#     local updated
#     updated="$(cat /tmp/dpfm-panel-list.txt)"
#     rm -f /tmp/dpfm-panel-list.txt
#     gsettings set org.mate.panel object-id-list "$updated" || return 1
#
#     gsettings set "org.mate.panel.object:${object_path}" object-type 'launcher' || return 1
#     gsettings set "org.mate.panel.object:${object_path}" toplevel-id 'top' || true
#     gsettings set "org.mate.panel.object:${object_path}" position 0 || true
#     gsettings set "org.mate.panel.object:${object_path}" panel-right-stick false || true
#     gsettings set "org.mate.panel.object:${object_path}" locked false || true
#     gsettings set "org.mate.panel.object:${object_path}" launcher-location "$DESKTOP_FILE" || return 1
#
#     return 0
# }
#
# if pin_to_mate_panel; then
#     echo ""
#     echo "--> The ThreeOSFileManager launcher has been successfully installed!"
#     echo "--> And this should have been pinned to your MATE panel (your screen may have flickered)."
#     echo "--> If not, you can launch it from the Application menu and drag it from there."
#     echo ""
# else
#     echo ""
#     echo "--> The ThreeOSFileManager launcher has been successfully installed!"
#     echo "--> However, auto-pinning it to the MATE panel could not be completed in this session."
#     echo "--> To accomplish this, you can launch it from the Application menu and drag it from there."
#     echo ""
# fi
