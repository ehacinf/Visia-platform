#!/bin/zsh
ROOT="${0:A:h:h}"
for service in api web; do
  file="$ROOT/.runtime/$service.pid"
  if [[ -f "$file" ]]; then
    pid="$(cat "$file")"
    kill "$pid" 2>/dev/null || true
    rm -f "$file"
  fi
done
echo "VIS IA detenida"

