#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo ".env dosyası .env.example üzerinden oluşturuldu."
fi

if [ ! -x "$ROOT_DIR/.venv/bin/uvicorn" ]; then
  echo "Python sanal ortamı hazırlanıyor..."
  rm -rf "$ROOT_DIR/.venv"
  python3 -m venv "$ROOT_DIR/.venv"
  "$ROOT_DIR/.venv/bin/pip" install -r "$ROOT_DIR/backend/requirements.txt"
fi

if [ ! -f "frontend/dist/index.html" ]; then
  echo "Frontend üretim paketi derleniyor..."
  npm --prefix frontend install
  npm --prefix frontend run build
fi

echo "Build Ledger — İnşaat Yönetim Paneli başlatılıyor -> http://127.0.0.1:8000"
exec "$ROOT_DIR/.venv/bin/uvicorn" app.main:app --app-dir "$ROOT_DIR/backend" --host 127.0.0.1 --port 8000
