#!/usr/bin/env bash
set -euo pipefail

if command -v apt-get >/dev/null 2>&1; then
  if command -v sudo >/dev/null 2>&1 && [ "$(id -u)" -ne 0 ]; then
    sudo apt-get update -qq
    sudo apt-get install -y -qq ffmpeg fonts-dejavu-core
  else
    apt-get update -qq
    apt-get install -y -qq ffmpeg fonts-dejavu-core
  fi
fi

python3 -m pip install --no-cache-dir -r requirements.txt
