#!/usr/bin/env bash
# Copy the ticker onto a Pico 2 W that already runs MicroPython, then reset it.
# Needs mpremote:  pipx install mpremote   (or: pip install --user mpremote)
# Usage: ./deploy.sh [port]     e.g. ./deploy.sh /dev/ttyACM0  (default: auto)
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f config.py ]; then
  echo "config.py not found: cp config.example.py config.py and fill it in first." >&2
  exit 1
fi

CONNECT=(connect "${1:-auto}")
mpremote "${CONNECT[@]}" mkdir :lib 2>/dev/null || true
mpremote "${CONNECT[@]}" \
  cp lib/ticker.py lib/display.py lib/ssd1306.py lib/net.py lib/piledger.py :lib/ + \
  cp config.py main.py : + \
  reset
echo "Deployed. Watch the output with:  mpremote ${CONNECT[*]} repl   (Ctrl-] to quit)"
