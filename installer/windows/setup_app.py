"""Графический установщик Windows (tkinter, без сторонних программ)."""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import threading
import winreg
import zipfile
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    print("Ошибка: нужен Python с модулем tkinter")
    raise SystemExit(1)

APP_TITLE = "СИРС развитие логического мышления"
APP_ID = "sirs-aso-logic"
APP_EXE = "SIRS-Logic.exe"
BUNDLE_ZIP = "app-bundle.zip"
REG_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_ID}"


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin() -> None:
    params = " ".join(f'"{arg}"' for arg in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)


def bundle_zip_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / BUNDLE_ZIP
    return Path(__file__).resolve().parent.parent / "staging" / BUNDLE_ZIP


def default_install_dir() -> Path:
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    return Path(program_files) / "SIRS-Logic"


def start_menu_dir() -> Path:
    program_data = os.environ.get("ProgramData", r"C:\ProgramData")
    return Path(program_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / APP_TITLE


def create_shortcut(lnk_path: Path, target: Path, description: str) -> None:
    lnk_path.parent.mkdir(parents=True, exist_ok=True)
    ps = (
        f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{lnk_path}');"
        f"$s.TargetPath = '{target}';"
        f"$s.WorkingDirectory = '{target.parent}';"
        f"$s.Description = '{description}';"
        f"$s.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def write_uninstaller(install_dir: Path) -> Path:
    uninstall_ps1 = install_dir / "Uninstall.ps1"
    uninstall_cmd = install_dir / "Uninstall.cmd"
    script = f"""# Uninstall {APP_TITLE}
$ErrorActionPreference = 'SilentlyContinue'
$installDir = '{install_dir}'
$startMenu = '{start_menu_dir()}'
$desktop = [Environment]::GetFolderPath('Desktop')
Remove-Item -LiteralPath "$startMenu" -Recurse -Force
Remove-Item -LiteralPath "$desktop\\{APP_TITLE}.lnk" -Force
Remove-Item -LiteralPath "HKLM:\\{REG_KEY}" -Force
Remove-Item -LiteralPath $installDir -Recurse -Force
"""
    uninstall_ps1.write_text(script, encoding="utf-8")
    uninstall_cmd.write_text(
        f'@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "{uninstall_ps1}"\r\n',
        encoding="utf-8",
    )
    return uninstall_cmd


def register_uninstall(install_dir: Path, version: str, uninstall_cmd: Path) -> None:
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, REG_KEY) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_TITLE)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, "СИРС")
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
        winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, str(uninstall_cmd))
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(install_dir / APP_EXE))
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)


def extract_bundle(zip_path: Path, install_dir: Path, progress_cb) -> None:
    install_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        members = [m for m in zf.namelist() if m.startswith("SIRS-Logic/")]
        total = max(len(members), 1)
        for idx, member in enumerate(members, 1):
            rel = member.split("/", 1)[1] if "/" in member else member
            if not rel:
                continue
            target = install_dir / rel
            if member.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            progress_cb(idx, total)


def read_version() -> str:
    if getattr(sys, "frozen", False):
        version_file = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "version.txt"
    else:
        version_file = Path(__file__).resolve().parents[1] / "version.txt"
    if version_file.exists():
        return version_file.read_text(encoding="utf-8").strip()
    return "1.0.0"


class InstallerApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(f"Установка — {APP_TITLE}")
        self.root.resizable(False, False)
        self.root.geometry("520x320")

        self.install_dir = tk.StringVar(value=str(default_install_dir()))
        self.desktop_shortcut = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Выберите каталог и нажмите «Установить».")
        self.progress = tk.DoubleVar(value=0.0)

        pad = {"padx": 16, "pady": 6}
        tk.Label(self.root, text=APP_TITLE, font=("Segoe UI", 12, "bold")).pack(**pad, anchor="w")
        tk.Label(self.root, text="Мастер установки программы", font=("Segoe UI", 10)).pack(padx=16, anchor="w")

        frame = tk.Frame(self.root)
        frame.pack(fill="x", **pad)
        tk.Label(frame, text="Каталог установки:").pack(anchor="w")
        row = tk.Frame(frame)
        row.pack(fill="x", pady=4)
        tk.Entry(row, textvariable=self.install_dir).pack(side="left", fill="x", expand=True)
        tk.Button(row, text="Обзор…", command=self._browse).pack(side="left", padx=(8, 0))

        tk.Checkbutton(self.root, text="Создать значок на рабочем столе", variable=self.desktop_shortcut).pack(
            padx=16, anchor="w"
        )

        ttk.Progressbar(self.root, variable=self.progress, maximum=100).pack(fill="x", padx=16, pady=8)
        tk.Label(self.root, textvariable=self.status, wraplength=480, justify="left").pack(padx=16, anchor="w")

        btns = tk.Frame(self.root)
        btns.pack(fill="x", padx=16, pady=12)
        self.install_btn = tk.Button(btns, text="Установить", width=14, command=self._start_install)
        self.install_btn.pack(side="right")
        tk.Button(btns, text="Отмена", width=10, command=self.root.destroy).pack(side="right", padx=(0, 8))

    def _browse(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.install_dir.get())
        if chosen:
            self.install_dir.set(chosen)

    def _start_install(self) -> None:
        install_dir = Path(self.install_dir.get().strip())
        zip_path = bundle_zip_path()
        if not zip_path.exists():
            messagebox.showerror("Ошибка", f"Не найден архив программы:\n{zip_path}")
            return
        if install_dir.exists() and any(install_dir.iterdir()):
            if not messagebox.askyesno("Подтверждение", f"Каталог не пуст:\n{install_dir}\n\nПродолжить установку?"):
                return

        self.install_btn.config(state="disabled")

        def worker() -> None:
            try:
                self._set_status("Распаковка файлов…")

                def on_progress(done: int, total: int) -> None:
                    pct = 100.0 * done / total
                    self.root.after(0, lambda: self.progress.set(pct))

                extract_bundle(zip_path, install_dir, on_progress)

                self._set_status("Создание ярлыков…")
                menu_dir = start_menu_dir()
                create_shortcut(menu_dir / f"{APP_TITLE}.lnk", install_dir / APP_EXE, APP_TITLE)
                if self.desktop_shortcut.get():
                    desktop = Path(os.path.join(os.environ["USERPROFILE"], "Desktop"))
                    create_shortcut(desktop / f"{APP_TITLE}.lnk", install_dir / APP_EXE, APP_TITLE)

                self._set_status("Регистрация удаления…")
                uninstall_cmd = write_uninstaller(install_dir)
                register_uninstall(install_dir, read_version(), uninstall_cmd)

                self.root.after(0, lambda: self._done(install_dir))
            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("Ошибка установки", str(exc)))
                self.root.after(0, lambda: self.install_btn.config(state="normal"))

        threading.Thread(target=worker, daemon=True).start()

    def _set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status.set(text))

    def _done(self, install_dir: Path) -> None:
        self.progress.set(100)
        self.status.set("Установка завершена.")
        if messagebox.askyesno("Готово", f"Программа установлена в:\n{install_dir}\n\nЗапустить сейчас?"):
            subprocess.Popen([str(install_dir / APP_EXE)], cwd=str(install_dir))
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    if sys.platform != "win32":
        print("Этот установщик предназначен для Windows.")
        raise SystemExit(1)
    if not is_admin():
        relaunch_as_admin()
        raise SystemExit(0)
    InstallerApp().run()


if __name__ == "__main__":
    main()
