#!/usr/bin/env bash
# One command, no dependencies: replay the recorded snapshot.
#
# Every argument reaches the CLI unchanged, so `./run.sh scan --live` and
# `./run.sh demo --mint <addr>` work; with no arguments it runs `demo`.
set -euo pipefail
cd "$(dirname "$0")"
if [ "$#" -eq 0 ]; then
  set -- demo
fi
exec python3 -m soundings "$@"
