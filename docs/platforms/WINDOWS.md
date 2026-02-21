# Windows Build & Install

## First-time setup (developer)

In PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install PySide6 psutil watchdog send2trash pyinstaller
```

Run in dev mode:

```powershell
.\.venv\Scripts\Activate.ps1
python dev.py
```

## Build executable (current known commands)

Legacy notes used:

```powershell
pyinstaller DualPaneFileManager.spec --noconfirm
```

Clean rebuild used:

```powershell
Remove-Item -Recurse -Force dist\DualPaneFileManager
pyinstaller DualPaneFileManager.spec --noconfirm
```

## Notes

- `DualPaneFileManager.spec` is not currently present in the repo root.
- Current repo includes `VaultPane.spec`; Windows packaging flow should be verified and finalized in a dedicated Windows pass.
