# Ubuntu

## For end users: install the prebuilt app (admin rights are not required)

Use this path if you only want to install and run ThreeOS File Manager. You do not need to build it from source.

1. On the [ThreeOS File Manager GitHub Releases page](https://github.com/Scott-Kaplan/threeos-file-manager/releases), download the latest Ubuntu asset: `ThreeOSFileManager-ubuntu-mate-24.04.zip`.
2. Open a terminal and go to the folder containing the downloaded archive, for example `cd ~/Downloads`.
3. Install the Qt runtime dependency if it is not already installed. This system package step requires administrator authorization:

	```bash
	sudo apt install libxcb-cursor0
	```

4. Extract and install the launcher:

	```bash
	unzip -o ThreeOSFileManager-ubuntu-mate-24.04.zip
	cd ThreeOSFileManager
	bash install_launcher.sh
	```

The launcher is installed for your user account. You can then open ThreeOS File Manager from the Applications menu.

## For developers and maintainers

### Set up the source environment

```text
sudo apt install python3.12-venv libxcb-cursor0
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
```

### Run in development mode

```text
source .venv/bin/activate
python dev.py
```

### Build a distributable zip

```text
bash -n packaging/ubuntu/install_launcher.sh
bash -n packaging/ubuntu/build_zip.sh
bash packaging/ubuntu/build_zip.sh
```

Expected output:

- `dist/ThreeOSFileManager-ubuntu-mate-24.04.zip`

### Build and install on this computer

This automated workflow downloads the source, installs build dependencies, builds the distributable, and installs the app. It may request administrator authorization for system packages and asks before running package-install commands.

1. Download the [build-and-install script](https://github.com/Scott-Kaplan/threeos-file-manager/blob/main/build_ThreeOsFileManager_distributable_and_install_it_on_this_computer.sh).
2. Open a terminal in the folder where you saved it.
3. Run `bash build_ThreeOsFileManager_distributable_and_install_it_on_this_computer.sh`.