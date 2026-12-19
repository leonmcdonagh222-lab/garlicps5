#!/usr/bin/env bash
# Launch Josiah Saves desktop app from source on macOS (double-click in Finder).
set -e
cd "$(dirname "$0")/.."
if [ -x ".venv/bin/python" ]; then
  exec .venv/bin/python desktop.py "$@"
fi
exec python3 desktop.py "$@"
