#!/bin/zsh
set -e
ROOT="${0:A:h:h}"
mkdir -p "$ROOT/.runtime"
if [[ -f "$ROOT/.runtime/api.pid" ]] && kill -0 "$(cat "$ROOT/.runtime/api.pid")" 2>/dev/null; then echo "API ya iniciada"; else
  cd "$ROOT/apps/api"
  nohup .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 > "$ROOT/.runtime/api.log" 2>&1 &
  echo $! > "$ROOT/.runtime/api.pid"
fi
if [[ -f "$ROOT/.runtime/web.pid" ]] && kill -0 "$(cat "$ROOT/.runtime/web.pid")" 2>/dev/null; then echo "Web ya iniciada"; else
  cd "$ROOT/apps/web"
  nohup npm run dev -- --host 127.0.0.1 > "$ROOT/.runtime/web.log" 2>&1 &
  echo $! > "$ROOT/.runtime/web.pid"
fi

