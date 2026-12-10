#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -f dist/qiujing_claim_matrix-0.1.0-py3-none-any.whl ]; then echo "Verified wheel missing; see docs/build.md." >&2; exit 1; fi
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/python -m pip install --no-index --no-deps dist/qiujing_claim_matrix-0.1.0-py3-none-any.whl
printf '%s\n' 'Open http://127.0.0.1:8765/ in your browser. Ctrl+C to stop.'
exec .venv/bin/python -m claim_matrix ui --workspace claim-matrix-workspace.sqlite3
