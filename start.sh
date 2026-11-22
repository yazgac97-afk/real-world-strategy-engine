#!/usr/bin/env sh
cd "$(dirname "$0")"
# stop an older copy still listening on 8765
if command -v lsof >/dev/null 2>&1; then
  for p in $(lsof -ti tcp:8765 -sTCP:LISTEN 2>/dev/null); do kill "$p" 2>/dev/null; done
fi
python3 backend/server.py
