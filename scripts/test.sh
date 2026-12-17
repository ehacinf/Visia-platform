#!/bin/zsh
set -e
ROOT="${0:A:h:h}"
cd "$ROOT/apps/api" && .venv/bin/pytest
cd "$ROOT/apps/web" && npm run test -- --run && npm run build

