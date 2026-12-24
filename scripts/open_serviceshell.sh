#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
export DYLD_LIBRARY_PATH="/opt/homebrew/lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"

exec "$ROOT/.venv/bin/python" "$ROOT/vendor/Sony-PMCA-RE/pmca-console.py" serviceshell "$@"
