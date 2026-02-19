#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -x ".venv/bin/python" ]]; then
    echo "Error: .venv not found. Create it first with: python3 -m venv .venv"
    exit 1
fi

source .venv/bin/activate

if ! command -v pyinstaller >/dev/null 2>&1; then
    echo "Installing PyInstaller in .venv..."
    pip install pyinstaller
fi

if ! command -v sips >/dev/null 2>&1 || ! command -v iconutil >/dev/null 2>&1; then
    echo "Error: macOS tools sips/iconutil are required but were not found."
    exit 1
fi

ICON_PNG="resources/icon.png"
if [[ ! -f "$ICON_PNG" ]]; then
    echo "Error: $ICON_PNG not found"
    exit 1
fi

BUILD_MAC_DIR="build/macos"
ICONSET_DIR="$BUILD_MAC_DIR/AppIcon.iconset"
ICON_ICNS="$BUILD_MAC_DIR/AppIcon.icns"

rm -rf build dist "Dual Pane File Manager.spec"
mkdir -p "$ICONSET_DIR"

sips -z 16 16     "$ICON_PNG" --out "$ICONSET_DIR/icon_16x16.png" >/dev/null
sips -z 32 32     "$ICON_PNG" --out "$ICONSET_DIR/icon_16x16@2x.png" >/dev/null
sips -z 32 32     "$ICON_PNG" --out "$ICONSET_DIR/icon_32x32.png" >/dev/null
sips -z 64 64     "$ICON_PNG" --out "$ICONSET_DIR/icon_32x32@2x.png" >/dev/null
sips -z 128 128   "$ICON_PNG" --out "$ICONSET_DIR/icon_128x128.png" >/dev/null
sips -z 256 256   "$ICON_PNG" --out "$ICONSET_DIR/icon_128x128@2x.png" >/dev/null
sips -z 256 256   "$ICON_PNG" --out "$ICONSET_DIR/icon_256x256.png" >/dev/null
sips -z 512 512   "$ICON_PNG" --out "$ICONSET_DIR/icon_256x256@2x.png" >/dev/null
sips -z 512 512   "$ICON_PNG" --out "$ICONSET_DIR/icon_512x512.png" >/dev/null
sips -z 1024 1024 "$ICON_PNG" --out "$ICONSET_DIR/icon_512x512@2x.png" >/dev/null
iconutil -c icns "$ICONSET_DIR" -o "$ICON_ICNS"

pyinstaller --noconfirm --clean --windowed \
    --name "Dual Pane File Manager" \
    --icon "$ICON_ICNS" \
    --osx-bundle-identifier "com.pyside6.dualpanefilemanager" \
    --add-data "resources:resources" \
    main.py

APP_BUNDLE="dist/Dual Pane File Manager.app"
if [[ ! -d "$APP_BUNDLE" ]]; then
    echo "Error: build did not produce app bundle at $APP_BUNDLE"
    exit 1
fi

PLIST="$APP_BUNDLE/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleName Dual Pane File Manager" "$PLIST" || true
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName Dual Pane File Manager" "$PLIST" || true
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.pyside6.dualpanefilemanager" "$PLIST" || true

codesign --force --deep --sign - "$APP_BUNDLE" >/dev/null

PKG_DIR="dist/DualPaneFileManager-macOS"
rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR"
cp -R "$APP_BUNDLE" "$PKG_DIR/"
cp -f "packaging/macos/install_launcher.sh" "$PKG_DIR/install_launcher.sh"
cp -f "packaging/macos/uninstall_launcher.sh" "$PKG_DIR/uninstall_launcher.sh"
chmod +x "$PKG_DIR/install_launcher.sh"
chmod +x "$PKG_DIR/uninstall_launcher.sh"

ZIP_PATH="dist/DualPaneFileManager-macOS.zip"
rm -f "$ZIP_PATH"
(
    cd dist
    ditto -c -k --sequesterRsrc --keepParent "DualPaneFileManager-macOS" "DualPaneFileManager-macOS.zip"
)

echo "Created: $ZIP_PATH"
ls -lh "$ZIP_PATH"
