#!/usr/bin/env bash
# SARIDPOL VISTA - local environment setup (PHASE 1: prepares the venv only).
# Usage: bash scripts/setup.sh
set -euo pipefail

cd "$(dirname "$0")/.."

if ! command -v python >/dev/null 2>&1; then
  echo "ERROR: python not found in PATH" >&2
  exit 1
fi

python -m venv .venv

if [ -f .venv/Scripts/activate ]; then
  # Windows (Git Bash)
  # shellcheck disable=SC1091
  source .venv/Scripts/activate
else
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example. Fill your own values."
fi

echo "Setup complete."
echo "Try: vista --version"
echo "Tests: pytest -q"
