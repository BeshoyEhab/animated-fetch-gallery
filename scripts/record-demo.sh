#!/bin/sh
# Record demo/demo.cast (needs asciinema and the package installed).
set -eu
cd "$(dirname "$0")/.."
mkdir -p demo
asciinema rec -f asciicast-v2 --overwrite \
  -c "timeout 5s animated-fetch --art pacman --info scripts/demo-info.sh" \
  demo/demo.cast
