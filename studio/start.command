#!/bin/bash
cd "$(dirname "$0")"
make >/dev/null || exit 1
python3 server.py &
PID=$!
sleep 1
open "http://127.0.0.1:7575"
wait $PID
