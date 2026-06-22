# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: единый Setup.exe (без Inno Setup)."""

from pathlib import Path

block_cipher = None
installer_dir = Path(SPECPATH).resolve()
staging_zip = installer_dir / "staging" / "app-bundle.zip"
version_file = installer_dir / "version.txt"

if not staging_zip.exists():
    raise SystemExit(f"Сначала создайте {staging_zip} (python installer/build_installer.py)")

datas = [
    (str(staging_zip), "."),
    (str(version_file), "."),
]

a = Analysis(
    [str(installer_dir / "windows" / "setup_app.py")],
    pathex=[str(installer_dir)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="SIRS-Logic-Setup",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=str(installer_dir / "assets" / "app.ico") if (installer_dir / "assets" / "app.ico").exists() else None,
)
