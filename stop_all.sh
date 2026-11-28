#!/bin/sh
cd "$(dirname "$0")" || exit 1
for f in webserver.pid publiclog.pid; do
  [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null && rm -f "$f"
done
echo "Stopped."
