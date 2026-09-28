# Ubuntu Build & Install

## First-time setup (developer)

```text
sudo apt install python3.12-venv libxcb-cursor0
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

Expected output:

- `dist/ThreeOSFileManager-ubuntu-mate-24.04.zip`

## End-user install (no admin)

The Ubuntu MATE Qt X11 backend requires `libxcb-cursor0`. Install it once with `sudo apt install libxcb-cursor0`.

1. Open a new terminal (not within Visual Studio code)
2. `cd ~/Downloads` (or to your preferred folder).
3. Download `ThreeOSFileManager-ubuntu-mate-24.04.zip`.
4. Unzip the archive `unzip -o ThreeOSFileManager-ubuntu-mate-24.04.zip`.
5. `cd ThreeOSFileManager`
6. Run `bash install_launcher.sh`

## Build distributable zip and install on this computer
1. Open a new terminal (not within Visual Studio code)
2. Open [the script's GitHub page](https://github.com/Scott-Kaplan/threeos-file-manager/blob/main/build_ThreeOsFileManager_distributable_and_install_it_on_this_computer.sh), then use GitHub's **Download raw file** control to save it into your Downloads directory (or to your preferred folder). The **Raw** view displays the script in the browser instead of downloading it.
3. cd into that directory
4. Run the script `bash build_ThreeOsFileManager_distributable_and_install_it_on_this_computer.sh` (optionally pass a destination directory for the ZIP as the first argument)

## Notes

- Launcher install script creates `ThreeOSFileManager.desktop` with display name `ThreeOS File Manager`.
