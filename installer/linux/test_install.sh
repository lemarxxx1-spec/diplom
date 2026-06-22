#!/bin/bash
# Автотест Linux-установщика (tar.gz + install.sh)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
TARBALL="$ROOT/dist/installer/sirs-logic-1.0.0-linux-src.tar.gz"
TEST_ROOT="/tmp/sirs-logic-install-test-$$"
INSTALL_DIR="/opt/sirs-logic"
LAUNCHER="/usr/bin/sirs-logic"
DESKTOP="/usr/share/applications/sirs-aso-logic.desktop"
PASS=0
FAIL=0

ok() { echo "[OK] $*"; PASS=$((PASS + 1)); }
bad() { echo "[FAIL] $*"; FAIL=$((FAIL + 1)); }

cleanup() {
  rm -rf "$TEST_ROOT"
  if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
    rm -rf "$INSTALL_DIR" "$LAUNCHER" "$DESKTOP" 2>/dev/null || true
    rm -f "/usr/share/icons/hicolor/256x256/apps/sirs-aso-logic.png" 2>/dev/null || true
  fi
}
trap cleanup EXIT

echo "==> Тест Linux-установщика SIRS-Logic"
echo "    tarball: $TARBALL"

[[ -f "$TARBALL" ]] && ok "tar.gz найден" || { bad "tar.gz не найден"; exit 1; }

mkdir -p "$TEST_ROOT"
tar -xzf "$TARBALL" -C "$TEST_ROOT"
PKG="$(find "$TEST_ROOT" -mindepth 1 -maxdepth 1 -type d | head -1)"
[[ -n "$PKG" && -f "$PKG/install.sh" ]] && ok "install.sh в архиве" || bad "install.sh отсутствует"
[[ -f "$PKG/main.py" ]] && ok "main.py в архиве" || bad "main.py отсутствует"
[[ -d "$PKG/assets" && -d "$PKG/data" ]] && ok "assets/data в архиве" || bad "assets/data отсутствуют"

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo ""
  echo "Для полного теста install.sh нужен root. Запуск: sudo bash $0"
  echo "Структура архива проверена."
  exit 0
fi

echo ""
echo "==> Установка (install.sh)..."
bash "$PKG/install.sh"

[[ -d "$INSTALL_DIR" ]] && ok "каталог $INSTALL_DIR" || bad "нет $INSTALL_DIR"
[[ -x "$LAUNCHER" ]] && ok "launcher $LAUNCHER" || bad "нет launcher"
[[ -f "$DESKTOP" ]] && ok "desktop-файл" || bad "нет desktop-файла"
[[ -x "$INSTALL_DIR/.venv/bin/python" ]] && ok "venv создан" || bad "venv не создан"

echo ""
echo "==> Проверка импортов PyQt6..."
if "$INSTALL_DIR/.venv/bin/python" - <<'PY'
import sys
sys.path.insert(0, "/opt/sirs-logic")
from ui.constants import APP_TITLE
from app_paths import bundle_root, data_read_dir
assert "СИРС" in APP_TITLE
assert (bundle_root() / "main.py").exists()
assert (data_read_dir() / "levels.json").exists()
print("imports_ok")
PY
then
  ok "импорты и пути приложения"
else
  bad "импорты или пути"
fi

echo ""
echo "==> Headless-запуск (5 сек)..."
export QT_QPA_PLATFORM=offscreen
timeout 5 "$INSTALL_DIR/.venv/bin/python" "$INSTALL_DIR/main.py" >/tmp/sirs-logic-headless.log 2>&1 &
APP_PID=$!
sleep 2
if kill -0 "$APP_PID" 2>/dev/null; then
  ok "приложение стартовало (offscreen)"
  kill "$APP_PID" 2>/dev/null || true
  wait "$APP_PID" 2>/dev/null || true
else
  if grep -qi "error\|traceback" /tmp/sirs-logic-headless.log; then
    bad "приложение упало при старте"
    tail -20 /tmp/sirs-logic-headless.log
  else
    ok "приложение завершилось без явной ошибки"
  fi
fi

echo ""
echo "==> Итог: OK=$PASS FAIL=$FAIL"
[[ "$FAIL" -eq 0 ]]
