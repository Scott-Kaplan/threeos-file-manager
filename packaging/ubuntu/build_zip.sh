#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

source .venv/bin/activate
rm -rf build dist
pyinstaller DualPaneFileManager.ubuntu.spec --noconfirm

APP_DIR="dist/DualPaneFileManager"
INTERNAL_DIR="$APP_DIR/_internal"

cp -f "$INTERNAL_DIR/install_launcher.sh" "$APP_DIR/install_launcher.sh"
cp -f "$INTERNAL_DIR/icon.ico" "$APP_DIR/icon.ico"
cp -f "$INTERNAL_DIR/icon.png" "$APP_DIR/icon.png"
chmod +x "$APP_DIR/install_launcher.sh"

rm -f dist/DualPaneFileManager-ubuntu-mate-24.04.zip
(cd dist && zip -rq DualPaneFileManager-ubuntu-mate-24.04.zip DualPaneFileManager)

echo "Created: dist/DualPaneFileManager-ubuntu-mate-24.04.zip"
