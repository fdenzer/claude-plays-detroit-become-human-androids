#!/usr/bin/env bash
# Copy the built player (site/build.sh) to the Mac mini, which serves it at
# https://gameplay.putput.download/ from ~/gameplay/www (no restart needed).
# The server, its LaunchAgent and the tunnel route are set up by infra/gameplay.sh in the
# Mac mini's status repo (abfahrtzeiten-muell-wetter-und-wetterstation), not here.
# scp, not rsync: macOS' openrsync doesn't talk to this PC's rsync.
#
# Usage:  site/deploy-macmini.sh [--no-video] [OUT]
#   --no-video   skip the 1.1 GB video (for page/subtitle-only changes)
set -euo pipefail
HOST="${HOST:-anoc@athenes-mac-mini.local}"
FILES=(index.html commentary.m4a subtitles.vtt letsplay-1080p.mp4)
if [ "${1:-}" = --no-video ]; then FILES=(index.html commentary.m4a subtitles.vtt); shift; fi
OUT="${1:-$HOME/.local/share/gameplay-site/www}"

cd "$OUT"
ssh "$HOST" 'mkdir -p ~/gameplay/www'
scp -q "${FILES[@]}" "$HOST:gameplay/www/"
for f in "${FILES[@]}"; do
  [ "$(sha256sum "$f" | cut -d' ' -f1)" = "$(ssh "$HOST" "shasum -a 256 ~/gameplay/www/$f" | cut -d' ' -f1)" ] \
    || { echo "checksum mismatch: $f" >&2; exit 1; }
done
echo "==> deployed ${FILES[*]} to $HOST:~/gameplay/www"
