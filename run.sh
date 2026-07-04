#!/usr/bin/env bash
# SilentGuard launcher script
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

.venv/bin/pip install --quiet -e .
.venv/bin/pip install --quiet PySide6 PyQtGraph psutil plyer

echo "Starting SilentGuard..."
.venv/bin/python -m silentguard
