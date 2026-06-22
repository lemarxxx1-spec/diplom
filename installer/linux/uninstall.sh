#!/bin/bash
set -euo pipefail
APP_ID="sirs-aso-logic"
INSTALL_DIR="/opt/sirs-logic"
rm -rf "$INSTALL_DIR" "/usr/bin/sirs-logic" "/usr/share/applications/${APP_ID}.desktop"
rm -f "/usr/share/icons/hicolor/256x256/apps/${APP_ID}.png"
echo "Удалено."
