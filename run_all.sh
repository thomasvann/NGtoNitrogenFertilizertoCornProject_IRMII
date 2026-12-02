#!/usr/bin/env bash
# Runs every script in order. Usage: bash run_all.sh
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
if [ ! -f data/BloombergData.xlsx ] && [ ! -f data/UFC1_1.xlsx ]; then
  echo "Missing data: put BloombergData.xlsx (and optionally UFC1_1.xlsx) in data/" >&2; exit 1
fi
for s in scripts/[0-9][0-9]_*.py; do
  echo "== $s"
  "$PY" "$s" > /dev/null
done
echo "Done. Figures are in output/figures and output/poster; numbers in output/results."
