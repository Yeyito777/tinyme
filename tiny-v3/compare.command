#!/bin/bash
set -eu
umask 077
cd "$HOME/.local/share/tiny/v3lab"
exec ../env/bin/python -B code/compare.py "$@"
