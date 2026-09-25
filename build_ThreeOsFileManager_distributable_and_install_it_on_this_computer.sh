#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DOWNLOAD_DIR="${1:-$HOME/Downloads}"
mkdir -p "$DOWNLOAD_DIR"

cd "$SCRIPT_DIR"
rm -rf threeos-file-manager
git clone git@github.com:Scott-Kaplan/threeos-file-manager.git
cd threeos-file-manager

sudo apt install python3.12-venv libxcb-cursor0
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
bash -n packaging/ubuntu/install_launcher.sh
bash -n packaging/ubuntu/build_zip.sh
bash packaging/ubuntu/build_zip.sh

mv dist/ThreeOSFileManager-ubuntu-mate-24.04.zip "$DOWNLOAD_DIR/"
cd "$DOWNLOAD_DIR"
unzip -o ThreeOSFileManager-ubuntu-mate-24.04.zip
cd ThreeOSFileManager
bash install_launcher.sh
