# Ubuntu Build & Install

## First-time setup (developer)

```text
sudo apt install python3.12-venv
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
bash -n packaging/ubuntu/install_launcher.sh
bash -n packaging/ubuntu/build_zip.sh
bash packaging/ubuntu/build_zip.sh
```

Current expected output:

- `dist/ThreeOSFileManager-ubuntu-mate-24.04.zip`

## End-user install (no admin)

1. Download `ThreeOSFileManager-ubuntu-mate-24.04.zip`.
2. Unzip the archive.
3. `cd ThreeOSFileManager`
4. Run `bash install_launcher.sh`

## Notes

- Launcher install script creates `ThreeOSFileManager.desktop` with display name `ThreeOS File Manager`.
