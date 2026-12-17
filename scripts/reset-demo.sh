#!/bin/zsh
set -e
ROOT="${0:A:h:h}"
"$ROOT/scripts/stop.sh"
cd "$ROOT/apps/api"
rm -f visia-dev.db
.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed
echo "Datos de demostración regenerados"

