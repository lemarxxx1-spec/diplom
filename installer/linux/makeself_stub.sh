#!/bin/bash
# Самораспаковывающийся установщик SIRS-Logic (всё уже внутри, без apt/pip/python).
set -euo pipefail

APP_NAME="СИРС развитие логического мышления"
APP_ID="sirs-aso-logic"
INSTALL_DIR="/opt/sirs-logic"
LAUNCHER="/usr/bin/sirs-logic"
DESKTOP="/usr/share/applications/${APP_ID}.desktop"
MARKER="__ARCHIVE_BELOW__"
BUNDLE_DIR="SIRS-Logic"

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  echo "Установщик: ${APP_NAME}"
  echo "Запуск:  sudo bash SIRS-Logic-Setup-*-linux-amd64.run"
  echo "         или:  chmod +x файл.run && sudo ./файл.run"
  exit 0
fi

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo "==> Для установки нужны права администратора."
  echo "    Повторный запуск через sudo..."
  exec sudo bash "$0" "$@"
fi

echo "==> Установка: ${APP_NAME}"
TMP="$(mktemp -d)"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

SKIP="$(awk "/^${MARKER}\$/ {print NR + 1; exit 0; }" "$0")"
if [[ -z "$SKIP" ]]; then
  echo "Ошибка: повреждён установщик (нет метки архива)."
  exit 1
fi

echo "==> Распаковка..."
tail -n +"${SKIP}" "$0" | tar xz -C "$TMP"

if [[ ! -x "$TMP/${BUNDLE_DIR}/SIRS-Logic" ]]; then
  echo "Ошибка: не найден $TMP/${BUNDLE_DIR}/SIRS-Logic"
  exit 1
fi

echo "==> Копирование в ${INSTALL_DIR}..."
rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
cp -a "$TMP/${BUNDLE_DIR}/." "$INSTALL_DIR/"

cat > "$LAUNCHER" <<EOF
#!/bin/sh
exec ${INSTALL_DIR}/SIRS-Logic "\$@"
EOF
chmod 755 "$LAUNCHER"

cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=${APP_NAME}
Comment=Обучающая система логического мышления
Exec=${LAUNCHER}
Icon=${APP_ID}
Terminal=false
Categories=Education;
StartupWMClass=SIRS-Logic
EOF

if [[ -f "$INSTALL_DIR/assets/app.png" ]]; then
  ICON_SRC="$INSTALL_DIR/assets/app.png"
elif [[ -f "$INSTALL_DIR/_internal/assets/app.png" ]]; then
  ICON_SRC="$INSTALL_DIR/_internal/assets/app.png"
else
  ICON_SRC=""
fi
if [[ -n "$ICON_SRC" ]]; then
  mkdir -p "/usr/share/icons/hicolor/256x256/apps"
  cp "$ICON_SRC" "/usr/share/icons/hicolor/256x256/apps/${APP_ID}.png"
fi

cat > "$INSTALL_DIR/uninstall.sh" <<'UNINSTALL'
#!/bin/bash
set -euo pipefail
APP_ID="sirs-aso-logic"
INSTALL_DIR="/opt/sirs-logic"
if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  exec sudo bash "$0" "$@"
fi
rm -rf "$INSTALL_DIR" "/usr/bin/sirs-logic" "/usr/share/applications/${APP_ID}.desktop"
rm -f "/usr/share/icons/hicolor/256x256/apps/${APP_ID}.png"
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications || true
fi
echo "Программа удалена. Данные пользователя: ~/.local/share/sirs-aso-logic/"
UNINSTALL
chmod 755 "$INSTALL_DIR/uninstall.sh"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications || true
fi

echo ""
echo "Готово! Запуск:  sirs-logic"
echo "Или: Пуск → Образование → ${APP_NAME}"
echo "Удаление:  sudo /opt/sirs-logic/uninstall.sh"
exit 0

__ARCHIVE_BELOW__
