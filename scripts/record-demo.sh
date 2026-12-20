#!/bin/sh
# Record demo/demo.cast (requires asciinema, animated-fetch and this package).
set -eu
cd "$(dirname "$0")/.."
mkdir -p demo
asciinema rec -f asciicast-v2 --overwrite \
  -c "timeout 5s animated-fetch --art pacman --info scripts/demo-info.sh" \
  demo/demo.cast
