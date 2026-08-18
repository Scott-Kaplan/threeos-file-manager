# macOS Build & Install

## First-time setup (developer)

```text
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
```

Run in dev mode:

```text
source .venv/bin/activate
python dev.py
```

## Build distributable zip

```text
bash -n packaging/macos/install_launcher.sh
bash -n packaging/macos/uninstall_launcher.sh
bash -n packaging/macos/build_zip.sh
bash packaging/macos/build_zip.sh
```

Expected output:

- `dist/ThreeOSFileManager-macOS.zip`

## End-user install (no admin)

1. Download `ThreeOSFileManager-macOS.zip`.
2. Unzip the archive.
3. `cd ThreeOSFileManager-macOS`
4. Run `bash install_launcher.sh`

This installs to:

- `~/Applications/ThreeOSFileManager.app`

## End-user uninstall (no admin)

From extracted `ThreeOSFileManager-macOS` folder:

```text
bash uninstall_launcher.sh
```
