#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
export DEBIAN_FRONTEND=noninteractive

echo "==> apt packages..."
apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv binutils \
  libgl1 libglib2.0-0 libxcb-xinerama0 libxcb-cursor0 libxkbcommon0 \
  libfontconfig1 libdbus-1-3 libx11-6 libxext6 libxrender1 libegl1 \
  > /dev/null

cd "$ROOT"
echo "==> venv + pip..."
python3 -m venv .venv-linux-build
# shellcheck disable=SC1091
source .venv-linux-build/bin/activate
pip install -q -r installer/requirements-build.txt -r requirements.txt
echo "==> PyInstaller..."
python -m PyInstaller --noconfirm --clean installer/sirs.spec
echo "==> pack .run..."
python installer/build_linux_run.py --pack-only
echo "==> done"
