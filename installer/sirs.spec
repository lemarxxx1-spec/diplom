# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: СИРС развитие логического мышления."""

import sys
from pathlib import Path

block_cipher = None
project_root = Path(SPECPATH).resolve().parent
installer_dir = Path(SPECPATH).resolve()

app_name = "SIRS-Logic"
version = (installer_dir / "version.txt").read_text(encoding="utf-8").strip()

datas = [
    (str(project_root / "assets"), "assets"),
    (str(project_root / "data"), "data"),
    (str(project_root / "settings.json"), "."),
]
_icon = installer_dir / "assets" / "app.png"
if _icon.exists():
    datas.append((str(_icon), "assets"))

hiddenimports = [
    "screens.admin_dialog",
    "screens.admin_screen",
    "screens.admin_teacher_screen",
    "screens.animal_grade_dialog",
    "screens.diag_wizard",
    "screens.grades_screen",
    "screens.help_screen",
    "screens.lesson_catalog",
    "screens.login_screen",
    "screens.main_menu",
    "screens.olympiad_results_screen",
    "screens.olympiad_testing",
    "screens.olympiad_wizard",
    "screens.placeholder",
    "screens.registration_screen",
    "screens.report_params_screen",
    "screens.reports_screen",
    "screens.results_screen",
    "screens.self_work_wizard",
    "screens.settings_screen",
    "screens.testing_screen",
    "services.admin_stats",
    "services.data_loader",
    "services.lesson_progress",
    "services.olympiad_history",
    "services.reports_export",
    "services.self_work_history",
    "services.self_work_params",
    "services.session",
    "services.settings",
    "services.task_type_progress",
    "services.teacher",
    "services.users",
    "tasks.loader",
    "tasks.olympiad_loader",
    "tasks.self_work_loader",
    "ui.adaptive",
    "ui.animal_grades",
    "ui.assets",
    "ui.constants",
    "ui.icons",
    "ui.main_window",
    "ui.norms",
    "ui.state",
    "ui.styles",
    "ui.video_dialog",
    "ui.widgets.common",
    "pyttsx3",
    "edge_tts",
    "docx",
]

a = Analysis(
    [str(project_root / "main.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tools"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=app_name,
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
    version=f"{installer_dir / 'windows' / 'version-info.txt'}" if sys.platform == "win32" else None,
    icon=str(installer_dir / "assets" / "app.ico") if (installer_dir / "assets" / "app.ico").exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=app_name,
)
