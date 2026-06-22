#!/bin/bash
# Установка на Astra Linux / Debian из исходного пакета
set -euo pipefail

APP_ID="sirs-aso-logic"
APP_NAME="СИРС развитие логического мышления"
INSTALL_DIR="/opt/sirs-logic"
LAUNCHER="/usr/bin/sirs-logic"

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo "Запустите: sudo bash install.sh"
  exit 1
fi

SRC="$(cd "$(dirname "$0")" && pwd)"

echo "==> Установка ${APP_NAME}..."
apt-get install -y python3 python3-pip python3-venv \
  libgl1 libglib2.0-0 libxcb-xinerama0 libxcb-cursor0 libxkbcommon0 \
  libfontconfig1 libdbus-1-3 libx11-6 libxext6 libxrender1 libegl1 \
  > /dev/null 2>&1 || true

rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
cp -a "$SRC"/{main.py,app_paths.py,requirements.txt,settings.json,assets,data,screens,services,tasks,ui} "$INSTALL_DIR/"

python3 -m venv "$INSTALL_DIR/.venv"
"$INSTALL_DIR/.venv/bin/pip" install -q -r "$INSTALL_DIR/requirements.txt"

cat > "$LAUNCHER" <<EOF
#!/bin/sh
exec $INSTALL_DIR/.venv/bin/python $INSTALL_DIR/main.py "\$@"
EOF
chmod 755 "$LAUNCHER"

DESKTOP="/usr/share/applications/${APP_ID}.desktop"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=${APP_NAME}
Comment=Обучающая система логического мышления
Exec=${LAUNCHER}
Icon=${APP_ID}
Terminal=false
Categories=Education;
EOF

if [[ -f "$SRC/app.png" ]]; then
  mkdir -p "/usr/share/icons/hicolor/256x256/apps"
  cp "$SRC/app.png" "/usr/share/icons/hicolor/256x256/apps/${APP_ID}.png"
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications || true
fi

echo "Готово. Запуск: sirs-logic"
