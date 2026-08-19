#!/usr/bin/env bash
set -euo pipefail

ZIP_PATH=""
TARGET_PATH=""
RESTART_PATH=""
PROCESS_ID=""
PLATFORM=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --zip-path)
            ZIP_PATH="$2"
            shift 2
            ;;
        --target-path)
            TARGET_PATH="$2"
            shift 2
            ;;
        --restart-path)
            RESTART_PATH="$2"
            shift 2
            ;;
        --process-id)
            PROCESS_ID="$2"
            shift 2
            ;;
        --platform)
            PLATFORM="$2"
            shift 2
            ;;
        *)
            echo "Unknown argument: $1" >&2
            exit 1
            ;;
    esac
done

if [[ -z "$ZIP_PATH" || -z "$TARGET_PATH" || -z "$RESTART_PATH" || -z "$PROCESS_ID" || -z "$PLATFORM" ]]; then
    echo "Missing required updater arguments." >&2
    exit 1
fi

for _ in $(seq 1 120); do
    if ! kill -0 "$PROCESS_ID" >/dev/null 2>&1; then
        break
    fi
    sleep 0.5
done

WORK_DIR="$(mktemp -d -t threeosfm-update-XXXXXX)"
cleanup() {
    rm -rf "$WORK_DIR"
}
trap cleanup EXIT

unzip -q "$ZIP_PATH" -d "$WORK_DIR"

if [[ "$PLATFORM" == "macos" ]]; then
    APP_SOURCE="$(find "$WORK_DIR" -maxdepth 3 -type d -name 'ThreeOSFileManager.app' | head -n 1)"
    if [[ -z "$APP_SOURCE" ]]; then
        echo "Unable to locate ThreeOSFileManager.app inside update archive." >&2
        exit 1
    fi

    rm -rf "$TARGET_PATH"
    ditto "$APP_SOURCE" "$TARGET_PATH"
    open "$TARGET_PATH"
    exit 0
fi

APP_SOURCE=""
if [[ -d "$WORK_DIR/ThreeOSFileManager" ]]; then
    APP_SOURCE="$WORK_DIR/ThreeOSFileManager"
else
    APP_SOURCE="$(find "$WORK_DIR" -maxdepth 2 -type d -name 'ThreeOSFileManager' | head -n 1)"
fi

if [[ -z "$APP_SOURCE" ]]; then
    echo "Unable to locate extracted ThreeOSFileManager folder inside update archive." >&2
    exit 1
fi

rm -rf "$TARGET_PATH"
mv "$APP_SOURCE" "$TARGET_PATH"
"$RESTART_PATH" >/dev/null 2>&1 &
