#!/bin/sh
# Chay tren Linux va macOS: sh start.sh
cd "$(dirname "$0")" || exit 1
PY=.venv/bin/python
if [ ! -f .venv/ready ]; then
  python3 -c 'import sys;sys.exit(sys.version_info<(3,11))' || { echo "Can Python 3.11 tro len"; exit 1; }
  python3 -m venv .venv && $PY -m pip install -r requirements.txt && touch .venv/ready || exit 1
fi
exec $PY app.py --lan
