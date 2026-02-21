# macOS Build & Install

## First-time setup (developer)

```bash
python3 --version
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
bash -n packaging/macos/install_launcher.sh
bash -n packaging/macos/uninstall_launcher.sh
bash -n packaging/macos/build_zip.sh
bash packaging/macos/build_zip.sh
```

Expected output:

- `dist/VaultPane-macOS.zip`

## End-user install (no admin)

1. Download `VaultPane-macOS.zip`.
2. Unzip the archive.
3. `cd VaultPane-macOS`
4. Run `bash install_launcher.sh`

This installs to:

- `~/Applications/VaultPane.app`

## End-user uninstall (no admin)

From extracted `VaultPane-macOS` folder:

```bash
bash uninstall_launcher.sh
```
