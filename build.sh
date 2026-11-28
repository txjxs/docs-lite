#!/usr/bin/env bash
# Render build: install backend deps, build frontend into frontend/dist
set -o errexit -o pipefail

pip install --upgrade pip
pip install -r backend/requirements.txt

command -v npm >/dev/null || { echo "npm not found on build image" >&2; exit 1; }
echo "node $(node --version), npm $(npm --version)"
cd frontend
npm ci
npm run build
