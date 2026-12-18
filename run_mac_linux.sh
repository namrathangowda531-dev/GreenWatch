#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
(cd frontend && npm install)
python3 -m flask --app app run --host 127.0.0.1 --port 5000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT
cd frontend && npm run dev
