#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LOG_PATH="installation-report-$(date +%Y%m%d-%H%M%S).log"
LOG_FILE="$SCRIPT_DIR/$LOG_PATH"
exec > >(tee "$LOG_FILE") 2>&1
exec 3>>"$LOG_FILE"
BASH_XTRACEFD=3
trap 'status=$?; trap - EXIT; printf "\nScript finished with exit status %s.\nInstallation report: %s\n" "$status" "$LOG_PATH"; exit "$status"' EXIT
set -x

DOWNLOAD_DIR="$HOME/Downloads"

DOWNLOAD_CHECK_DIR="$DOWNLOAD_DIR"
if [[ ! -d "$DOWNLOAD_CHECK_DIR" ]]; then
	DOWNLOAD_CHECK_DIR="$HOME"
fi

echo "This build and installation may use about 4 GiB of disk space at peak."
echo "Allow at least 5 GiB free.  This is what your system is currently using:"
df -h "$SCRIPT_DIR" "$DOWNLOAD_CHECK_DIR" | awk 'NR == 1 || !seen[$0]++'
read -r -p "Continue? [y/N] " response
case "$response" in
	[yY]|[yY][eE][sS]) ;;
	*) echo "Cancelled; no changes were made."; exit 0 ;;
esac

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
