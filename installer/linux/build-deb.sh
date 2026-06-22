#!/usr/bin/env bash
# Сборка .deb для Astra Linux SE (РЕД 1.7 / 1.8)
# Запуск на Linux: bash installer/linux/build-deb.sh [1.7|1.8]

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
INSTALLER="$ROOT/installer"
VERSION="$(tr -d ' \r\n' < "$INSTALLER/version.txt")"
ASTRA_TARGET="${1:-1.8}"
PKG_NAME="sirs-aso-logic"
STAGING="$ROOT/dist/deb-staging"
DIST="$ROOT/dist/deb"

echo "==> Сборка приложения PyInstaller..."
cd "$ROOT"
python3 -m pip install -q -r "$INSTALLER/requirements-build.txt" -r requirements.txt
python3 -m PyInstaller --noconfirm --clean "$INSTALLER/sirs.spec"

APP_DIR="$ROOT/dist/SIRS-Logic"
if [[ ! -d "$APP_DIR" ]]; then
  echo "Ошибка: не найден каталог $APP_DIR"
  exit 1
fi

rm -rf "$STAGING"
mkdir -p "$STAGING/DEBIAN"
mkdir -p "$STAGING/opt/$PKG_NAME"
mkdir -p "$STAGING/usr/share/applications"
mkdir -p "$STAGING/usr/share/icons/hicolor/256x256/apps"
mkdir -p "$STAGING/usr/bin"

cp -a "$APP_DIR/." "$STAGING/opt/$PKG_NAME/"

cat > "$STAGING/usr/bin/$PKG_NAME" <<'LAUNCHER'
#!/bin/sh
exec /opt/sirs-aso-logic/SIRS-Logic "$@"
LAUNCHER
chmod 755 "$STAGING/usr/bin/$PKG_NAME"

DESKTOP="$STAGING/usr/share/applications/$PKG_NAME.desktop"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=СИРС развитие логического мышления
Comment=Обучающая система словесно-логического мышления
Exec=/usr/bin/$PKG_NAME
Icon=$PKG_NAME
Terminal=false
Categories=Education;
StartupWMClass=SIRS-Logic
EOF

if [[ -f "$INSTALLER/assets/app.png" ]]; then
  cp "$INSTALLER/assets/app.png" "$STAGING/usr/share/icons/hicolor/256x256/apps/$PKG_NAME.png"
fi

if [[ "$ASTRA_TARGET" == "1.7" ]]; then
  CONTROL="$INSTALLER/linux/debian/control.astra1.7"
  SUFFIX="astra17"
else
  CONTROL="$INSTALLER/linux/debian/control.astra1.8"
  SUFFIX="astra18"
fi

sed "s/@VERSION@/$VERSION/g" "$CONTROL" > "$STAGING/DEBIAN/control"
cp "$INSTALLER/linux/debian/postinst" "$STAGING/DEBIAN/postinst"
cp "$INSTALLER/linux/debian/prerm" "$STAGING/DEBIAN/prerm"
chmod 755 "$STAGING/DEBIAN/postinst" "$STAGING/DEBIAN/prerm"

mkdir -p "$DIST"
OUTPUT="$DIST/${PKG_NAME}_${VERSION}_${SUFFIX}_amd64.deb"
dpkg-deb --build --root-owner-group "$STAGING" "$OUTPUT"

echo ""
echo "Готово: $OUTPUT"
echo "Установка: sudo dpkg -i \"$OUTPUT\" && sudo apt-get install -f -y"
