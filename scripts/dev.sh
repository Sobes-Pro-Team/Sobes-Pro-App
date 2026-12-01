#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_PATH="$ROOT_DIR/backend/dev.db"

port_free() {
  python3 - "$1" <<'PY'
import socket
import sys

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    sock.bind(("127.0.0.1", int(sys.argv[1])))
except OSError:
    raise SystemExit(1)
finally:
    sock.close()
PY
}

find_free_port() {
  python3 - <<'PY'
import socket

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.bind(("127.0.0.1", 0))
print(sock.getsockname()[1])
sock.close()
PY
}

if [[ -n "${API_PORT:-}" ]]; then
  if ! port_free "$API_PORT"; then
    echo "Порт $API_PORT занят. Укажите другой: API_PORT=8010 ./scripts/dev.sh" >&2
    exit 1
  fi
else
  API_PORT=8000
  if ! port_free "$API_PORT"; then
    API_PORT="$(find_free_port)"
    echo "→ Порт 8000 занят, использую $API_PORT"
  fi
fi

# Local developer mode: no registration, SQLite instead of Postgres.
# Override with DEMO_MODE=false to test the real login/registration flow.
export ENVIRONMENT=local
export DEMO_MODE="${DEMO_MODE:-true}"
export COOKIE_SECURE=false
export DATABASE_URL="sqlite+aiosqlite:///$DB_PATH"
export DEV_API_PROXY="http://127.0.0.1:$API_PORT"

cd "$ROOT_DIR/backend"
echo "→ Applying migrations to $DB_PATH"
uv run alembic upgrade head

echo "→ API: http://127.0.0.1:$API_PORT (DEMO_MODE=true)"
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port "$API_PORT" &
API_PID=$!

api_ready() {
  python3 - "$API_PORT" <<'PY'
import sys
import urllib.request

try:
    urllib.request.urlopen(
        f"http://127.0.0.1:{sys.argv[1]}/health", timeout=1
    )
except Exception:
    raise SystemExit(1)
PY
}

for _ in $(seq 1 60); do
  if api_ready; then
    break
  fi
  if ! kill -0 "$API_PID" 2>/dev/null; then
    echo "API не запустился. Смотрите ошибки выше." >&2
    exit 1
  fi
  sleep 0.5
done

if ! api_ready; then
  echo "API не ответил на /health. Смотрите ошибки выше." >&2
  exit 1
fi

cd "$ROOT_DIR/frontend"
echo "→ Frontend: https://localhost:5273"
npm run dev &
WEB_PID=$!

cleanup() {
  kill "$WEB_PID" 2>/dev/null || true
  kill "$API_PID" 2>/dev/null || true
  wait "$WEB_PID" 2>/dev/null || true
  wait "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait "$WEB_PID"
