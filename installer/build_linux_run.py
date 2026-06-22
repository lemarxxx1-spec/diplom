"""Сборка единого Linux-установщика .run (PyInstaller + self-extracting archive)."""
from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

INSTALLER_DIR = Path(__file__).resolve().parent
ROOT = INSTALLER_DIR.parent
DIST = ROOT / "dist"
APP_DIR = DIST / "SIRS-Logic"
OUT_DIR = DIST / "installer"
STUB = INSTALLER_DIR / "linux" / "makeself_stub.sh"
APP_NAME = "SIRS-Logic"


def _version() -> str:
    return (INSTALLER_DIR / "version.txt").read_text(encoding="utf-8").strip()


def _run(cmd: list[str], *, cwd: Path | None = None) -> None:
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=cwd or ROOT)


def _docker_root() -> str:
    win_root = str(ROOT).replace("\\", "/")
    if len(win_root) >= 2 and win_root[1] == ":":
        return f"/mnt/{win_root[0].lower()}{win_root[2:]}"
    return win_root


def build_pyinstaller_linux() -> None:
    _run([sys.executable, "-m", "pip", "install", "-q", "-r", str(INSTALLER_DIR / "requirements-build.txt")])
    _run([sys.executable, "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")])
    print("==> PyInstaller (Linux)...")
    _run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(INSTALLER_DIR / "sirs.spec")])


def build_pyinstaller_docker() -> None:
    docker_root = _docker_root()
    script = f"""
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv \
  binutils \
  libgl1 libglib2.0-0 libxcb-xinerama0 libxcb-cursor0 libxkbcommon0 \
  libfontconfig1 libdbus-1-3 libx11-6 libxext6 libxrender1 libegl1 \
  > /dev/null
cd {docker_root}
python3 -m pip install -q -r installer/requirements-build.txt -r requirements.txt
python3 -m PyInstaller --noconfirm --clean installer/sirs.spec
python3 installer/build_linux_run.py --pack-only
"""
    print("==> Сборка Linux-бинарника в Docker (debian:11-slim)...")
    _run(
        [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{ROOT}:{docker_root}",
            "-w",
            docker_root,
            "debian:11-slim",
            "bash",
            "-lc",
            script,
        ]
    )


def pack_run(app_dir: Path | None = None, out_path: Path | None = None) -> Path:
    app_dir = app_dir or APP_DIR
    exe = app_dir / APP_NAME
    if sys.platform == "win32":
        exe = app_dir / f"{APP_NAME}.exe"
    if not exe.exists():
        raise SystemExit(f"Ошибка: не найдена сборка {app_dir / APP_NAME}")

    if not STUB.is_file():
        raise SystemExit(f"Ошибка: нет {STUB}")

    version = _version()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = out_path or OUT_DIR / f"SIRS-Logic-Setup-{version}-linux-amd64.run"

    print("==> Упаковка .run установщика...")
    stub_bytes = STUB.read_bytes()
    if not stub_bytes.endswith(b"\n"):
        stub_bytes += b"\n"

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(app_dir, arcname=APP_NAME)

    with open(out_path, "wb") as out:
        out.write(stub_bytes)
        out.write(buf.getvalue())

    try:
        out_path.chmod(out_path.stat().st_mode | 0o111)
    except (OSError, AttributeError):
        pass

    size_mb = out_path.stat().st_size // 1024 // 1024
    print(f"==> Готово: {out_path} ({size_mb} МБ)")

    readme = INSTALLER_DIR / "УСТАНОВКА_LINUX.txt"
    if readme.is_file():
        dest = OUT_DIR / readme.name
        shutil.copy2(readme, dest)
        print(f"==> Инструкция: {dest}")

    return out_path


def build_linux_run(*, pack_only: bool = False) -> Path:
    if pack_only:
        return pack_run()

    if sys.platform.startswith("linux"):
        build_pyinstaller_linux()
        return pack_run()

    try:
        subprocess.run(["docker", "version"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise SystemExit(
            "Linux .run можно собрать только на Linux или через Docker.\n"
            "На Astra:  python3 installer/build_linux_run.py\n"
            "Или установите Docker Desktop и повторите сборку."
        ) from exc

    build_pyinstaller_docker()
    out = OUT_DIR / f"SIRS-Logic-Setup-{_version()}-linux-amd64.run"
    if not out.exists():
        raise SystemExit("Docker-сборка завершилась, но .run не найден")
    return out


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Сборка Linux .run установщика")
    parser.add_argument("--pack-only", action="store_true", help="Только упаковать dist/SIRS-Logic в .run")
    args = parser.parse_args()
    build_linux_run(pack_only=args.pack_only)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
