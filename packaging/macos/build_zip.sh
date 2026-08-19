#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -x ".venv/bin/python" ]]; then
    echo "Error: .venv not found. Create it first with: python3 -m venv .venv"
    exit 1
fi

source .venv/bin/activate
PYTHON_BIN=".venv/bin/python"

if ! command -v pyinstaller >/dev/null 2>&1; then
    echo "Installing PyInstaller in .venv..."
    "$PYTHON_BIN" -m pip install pyinstaller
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

rm -rf build dist "threeosfm.spec"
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

"$PYTHON_BIN" -m PyInstaller --noconfirm --clean --windowed \
    --name "threeosfm" \
    --icon "$ICON_ICNS" \
    --osx-bundle-identifier "com.threeosfm.app" \
    --add-data "resources:resources" \
    main.py

APP_BUNDLE="dist/ThreeOSFileManager.app"
if [[ ! -d "$APP_BUNDLE" ]]; then
    echo "Error: build did not produce app bundle at $APP_BUNDLE"
    exit 1
fi

PLIST="$APP_BUNDLE/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleName threeosfm" "$PLIST" || true
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName ThreeOS File Manager" "$PLIST" || true
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.threeosfm.app" "$PLIST" || true

codesign --force --deep --sign - "$APP_BUNDLE" >/dev/null

PKG_DIR="dist/ThreeOSFileManager-macOS"
rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR"
cp -R "$APP_BUNDLE" "$PKG_DIR/"
cp -f "packaging/macos/install_launcher.sh" "$PKG_DIR/install_launcher.sh"
cp -f "packaging/macos/uninstall_launcher.sh" "$PKG_DIR/uninstall_launcher.sh"
chmod +x "$PKG_DIR/install_launcher.sh"
chmod +x "$PKG_DIR/uninstall_launcher.sh"

ZIP_PATH="dist/ThreeOSFileManager-macOS.zip"
rm -f "$ZIP_PATH"
(
    cd dist
    ditto -c -k --sequesterRsrc --keepParent "ThreeOSFileManager-macOS" "ThreeOSFileManager-macOS.zip"
)

echo "Created: $ZIP_PATH"
ls -lh "$ZIP_PATH"
