# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
import re
import subprocess

from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_dynamic_libs
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH)
UBUNTU_SHIMS = ROOT / "build_support" / "pyinstaller" / "shims"

datas = []
binaries = []
hiddenimports = []
datas += collect_data_files('PySide6')
binaries += collect_dynamic_libs('PySide6')
hiddenimports += collect_submodules('PySide6')
ldconfig_output = subprocess.check_output(['ldconfig', '-p'], text=True)
xcb_cursor_libraries = re.findall(
    r'^\s*libxcb-cursor\.so\.0\s+.*=>\s*(\S+)\s*$',
    ldconfig_output,
    re.MULTILINE,
)
if not xcb_cursor_libraries:
    raise RuntimeError('libxcb-cursor.so.0 is required to build the Ubuntu bundle')
binaries.append((xcb_cursor_libraries[0], '.'))
datas += [
    (str(ROOT / 'packaging' / 'ubuntu' / 'install_launcher.sh'), '.'),
    (str(ROOT / 'resources' / 'icon.ico'), '.'),
    (str(ROOT / 'resources' / 'icon.png'), '.'),
]


a = Analysis(
    ['main.py'],
    pathex=[str(UBUNTU_SHIMS)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', '_tkinter'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ThreeOSFileManager',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['filemanager.png'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ThreeOSFileManager',
)
