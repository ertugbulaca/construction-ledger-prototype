#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo ".env dosyası .env.example üzerinden oluşturuldu."
fi

VENV_PYTHON="$ROOT_DIR/.venv/bin/python3"
if [ ! -x "$VENV_PYTHON" ]; then
  if [ -e "$ROOT_DIR/.venv" ]; then
    echo "Hata: .venv mevcut ancak Python bulunamadı. Mevcut ortam korunuyor; düzeltin veya kendiniz kaldırıp tekrar deneyin." >&2
    exit 1
  fi
  echo "Python sanal ortamı hazırlanıyor..."
  python3 -m venv "$ROOT_DIR/.venv"
fi

if ! "$VENV_PYTHON" -c "import fastapi, uvicorn, sqlalchemy, pydantic, pydantic_settings, bcrypt, jwt, pdfplumber, multipart, dotenv, httpx, pytest" >/dev/null 2>&1; then
  echo "Python bağımlılıkları kuruluyor..."
  "$VENV_PYTHON" -m pip install -r "$ROOT_DIR/backend/requirements.txt"
fi

if [ ! -f "frontend/dist/index.html" ]; then
  echo "Frontend üretim paketi derleniyor..."
  npm --prefix frontend install
  npm --prefix frontend run build
fi

echo "Build Ledger — İnşaat Yönetim Paneli başlatılıyor -> http://127.0.0.1:8000"
exec "$VENV_PYTHON" -m uvicorn app.main:app --app-dir "$ROOT_DIR/backend" --host 127.0.0.1 --port 8000
