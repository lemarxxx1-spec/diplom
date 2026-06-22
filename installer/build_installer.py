"""Сборка единого Setup.exe без Inno Setup — только Python + PyInstaller."""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

INSTALLER_DIR = Path(__file__).resolve().parent
ROOT = INSTALLER_DIR.parent
DIST = ROOT / "dist"
APP_DIR = DIST / "SIRS-Logic"
APP_EXE = "SIRS-Logic.exe"
SETUP_OUT = DIST / "installer"
STAGING = INSTALLER_DIR / "staging"
BUNDLE_ZIP = STAGING / "app-bundle.zip"


def _run(cmd: list[str]) -> None:
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=ROOT)


def _version() -> str:
    return (INSTALLER_DIR / "version.txt").read_text(encoding="utf-8").strip()


def build_app(skip: bool) -> None:
    if skip and (APP_DIR / APP_EXE).exists():
        print(f"==> Пропуск сборки приложения (уже есть: {APP_DIR})")
        return
    _run([sys.executable, "-m", "pip", "install", "-q", "-r", str(INSTALLER_DIR / "requirements-build.txt")])
    _run([sys.executable, "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")])
    print("==> PyInstaller: приложение...")
    _run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(INSTALLER_DIR / "sirs.spec")])
    if not (APP_DIR / APP_EXE).exists():
        raise SystemExit(f"Ошибка: не найден {APP_DIR / APP_EXE}")


def pack_bundle() -> None:
    print("==> Упаковка app-bundle.zip...")
    STAGING.mkdir(parents=True, exist_ok=True)
    if BUNDLE_ZIP.exists():
        BUNDLE_ZIP.unlink()
    with zipfile.ZipFile(BUNDLE_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(APP_DIR.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(APP_DIR.parent).as_posix())
    print(f"    {BUNDLE_ZIP} ({BUNDLE_ZIP.stat().st_size // 1024 // 1024} МБ)")


def build_setup_exe(skip_app: bool) -> Path:
    build_app(skip_app)
    pack_bundle()
    print("==> PyInstaller: установщик Setup.exe...")
    _run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(INSTALLER_DIR / "setup.spec")])
    version = _version()
    setup_name = f"SIRS-Logic-Setup-{version}-win64.exe"
    built = DIST / "SIRS-Logic-Setup" / "SIRS-Logic-Setup.exe"
    if not built.exists():
        built = DIST / "SIRS-Logic-Setup.exe"
    if not built.exists():
        candidates = list(DIST.rglob("SIRS-Logic-Setup.exe"))
        if not candidates:
            raise SystemExit("Ошибка: Setup.exe не создан PyInstaller")
        built = candidates[0]

    SETUP_OUT.mkdir(parents=True, exist_ok=True)
    final = SETUP_OUT / setup_name
    shutil.copy2(built, final)

    # Оставляем только установщик в dist/installer/
    print(f"==> Готово: {final}")
    return final


def main() -> int:
    parser = argparse.ArgumentParser(description="Сборка Setup.exe для Windows")
    parser.add_argument("--skip-app", action="store_true", help="Не пересобирать приложение, только Setup.exe")
    args = parser.parse_args()
    build_setup_exe(args.skip_app)
    print("")
    print("Для пользователя нужен только один файл из dist/installer/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
