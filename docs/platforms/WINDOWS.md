# Windows Build & Install

## First-time setup (developer)

From a fresh Windows 11 machine:

No admin privileges are required for the steps below.

1. Install prerequisites:
	- [Git for Windows](https://git-scm.com/download/win)
	- Python 3.12+ (64-bit) from [python.org](https://www.python.org/downloads/windows/) and enable **Add python.exe to PATH**

2. Open PowerShell and clone the repository:

```powershell
git clone "https://github.com/Scott-Kaplan/VaultPane.git"
cd VaultPane
```

3. Create and activate a virtual environment, then install dependencies:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
```

If script execution is blocked, run this once in the same PowerShell session and then re-run activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Run in dev mode:

```powershell
.\.venv\Scripts\Activate.ps1
python dev.py
```

## Build executable (current known commands)

Current expected command shape (once a Windows spec is present):

```powershell
pyinstaller VaultPane.spec --noconfirm
```

Clean rebuild used:

```powershell
Remove-Item -Recurse -Force dist\VaultPane -ErrorAction SilentlyContinue
pyinstaller VaultPane.spec --noconfirm
```

## Notes

- No Windows `*.spec` file is currently committed in repo root.
- Windows packaging flow still needs a dedicated verification pass once the spec/workflow is finalized.
