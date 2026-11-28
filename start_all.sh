#!/bin/sh
cd "$(dirname "$0")" || exit 1
[ -f configuration.py ] || { echo "Copy configuration_default.py to configuration.py and fill it in first."; exit 1; }
nohup python3 webserver.py >> webserver.out 2>&1 & echo $! > webserver.pid
nohup python3 publiclog.py >> publiclog.out 2>&1 & echo $! > publiclog.pid
echo "Started. Backend: http://127.0.0.1:65010  Public log: port 8080 (see configuration.py)"
