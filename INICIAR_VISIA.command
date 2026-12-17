#!/bin/zsh
set -e
cd "${0:A:h}"
./scripts/setup.sh
./scripts/dev.sh
echo "VIS IA disponible en http://localhost:5173"
if command -v open >/dev/null; then open http://localhost:5173; fi

