#!/usr/bin/env bash
# Installs the Python dependencies and checks for ffmpeg.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pip install -r requirements.txt
command -v ffmpeg >/dev/null || echo "Warning: ffmpeg not found — install it to render MP4 files."
echo "Ready. Try: python3 src/roses.py --stage 1"
