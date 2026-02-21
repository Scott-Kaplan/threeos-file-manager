# Ubuntu Build & Install

## First-time setup (developer)

```bash
sudo apt install python3.12-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
```

Run in dev mode:

```bash
source .venv/bin/activate
python dev.py
```

## Build distributable zip

```bash
bash -n packaging/ubuntu/install_launcher.sh
bash -n packaging/ubuntu/build_zip.sh
bash packaging/ubuntu/build_zip.sh
```

Current expected output (legacy name pending migration):

- `dist/DualPaneFileManager-ubuntu-mate-24.04.zip`

## End-user install (no admin)

1. Download `DualPaneFileManager-ubuntu-mate-24.04.zip`.
2. Unzip the archive.
3. `cd DualPaneFileManager`
4. Run `bash install_launcher.sh`

## Notes

- Launcher install script currently creates `dual-pane-file-manager.desktop` and display name `Dual Pane File Manager`.
- This is expected until non-macOS naming migration is completed.
