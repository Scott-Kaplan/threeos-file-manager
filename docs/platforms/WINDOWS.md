# Windows Build & Install

## First-time setup (developer)

From a fresh Windows 11 machine:

No admin privileges are required for the steps below.

1. Install prerequisites:
	- [Git for Windows](https://git-scm.com/download/win)
	- Python 3.12+ (64-bit) from [python.org](https://www.python.org/downloads/windows/) and enable **Add python.exe to PATH**

2. Open PowerShell and clone the repository:

```text
git clone https://github.com/Scott-Kaplan/threeos-file-manager.git
cd ThreeOSFileManager
```

3. Create and activate a virtual environment, then install dependencies:

```text
py -3 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
```

`-Scope Process` only applies to the current PowerShell window. If you close/reopen a terminal, run it again before `Activate.ps1`.

If you want this to persist for your user (no admin required), run once:

```text
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

If `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` is denied in your environment, use the no-script activation fallback:

```text
.\.venv\Scripts\activate.bat
```

Run in dev mode:

```text
.\.venv\Scripts\Activate.ps1
python dev.py
```

## Build executable

Verified on Windows 11 with the committed repo-root spec:

```text
\.venv\Scripts\pyinstaller.exe threeosfm.spec --noconfirm --clean
```

Clean rebuild used:

```text
Remove-Item -Recurse -Force dist\ThreeOSFileManager -ErrorAction SilentlyContinue
\.venv\Scripts\pyinstaller.exe threeosfm.spec --noconfirm --clean
```

Create the release zip used by the in-app updater:

```text
powershell -ExecutionPolicy Bypass -File packaging\windows\build_zip.ps1
```

Expected zip output:

- `dist\ThreeOSFileManager-windows.zip`

## Notes

- `threeosfm.spec` is committed in the repo root.
- Verified build output: `dist\ThreeOSFileManager\ThreeOSFileManager.exe`
- The in-app updater expects a Windows zip asset in GitHub Releases.

## Troubleshooting

If you see this error when running `python dev.py`:

- `Could not load the Qt platform plugin "windows" ...`

Your shell likely has stale Qt environment variables from another build/session.

In PowerShell, clear them and retry:

```text
Remove-Item Env:QT_PLUGIN_PATH -ErrorAction SilentlyContinue
Remove-Item Env:QT_QPA_PLATFORM_PLUGIN_PATH -ErrorAction SilentlyContinue
python dev.py
```
