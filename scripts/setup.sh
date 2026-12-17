#!/bin/zsh
set -e
ROOT="${0:A:h:h}"
cd "$ROOT/apps/api"
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv; fi
.venv/bin/pip install -r requirements.lock
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed
cd "$ROOT/apps/web"
npm install

