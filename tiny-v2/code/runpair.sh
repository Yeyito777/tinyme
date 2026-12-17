#!/bin/bash
set -euo pipefail
cd ~/.local/share/tiny/v2
for i in {1..180}; do
    if grep -q 'DONE base' base.log; then break; fi
    if grep -q 'Traceback' base.log; then tail base.log; exit 1; fi
    sleep 2
done
test -e base.safetensors
for variant in gate plain; do
  caffeinate -i ../env/bin/python -u fit.py "$variant" >"$variant.log" 2>&1 || { tail -20 "$variant.log"; exit 1; }
  tail -3 "$variant.log"
done
