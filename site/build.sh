#!/usr/bin/env bash
# Build the web player for gameplay.putput.download from one session's recordings into OUT
# (default ~/.local/share/gameplay-site/www, which the local test server serves).
#   letsplay-1080p.mp4  1080p re-encode of <session>/letsplay-cut.mp4 (NVENC; both audio tracks kept)
#   commentary.m4a      audio track 2 (voice only), played in sync by index.html
#   subtitles.vtt       <session>/letsplay-cut.srt without the [tag] prefixes
#   index.html          copied from site/
# The 1080p encode (~3 min) is skipped while it is newer than letsplay-cut.mp4.
#
# Usage:  [SESSION=recordings/session_001] site/build.sh [OUT]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HOME/.local/share/gameplay-site/www}"
SESSION="$ROOT/${SESSION:-recordings/session_001}"
SRC="$SESSION/letsplay-cut.mp4"
mkdir -p "$OUT"

if [ ! "$OUT/letsplay-1080p.mp4" -nt "$SRC" ]; then
  echo "==> letsplay-1080p.mp4"
  ffmpeg -hide_banner -loglevel error -stats -y -hwaccel cuda -hwaccel_output_format cuda -i "$SRC" \
    -map 0:v -map 0:a:0 -map 0:a:1 -vf scale_cuda=1920:1080 -fps_mode passthrough \
    -c:v h264_nvenc -preset p6 -tune hq -profile:v high -rc vbr -cq 23 -b:v 0 -maxrate 12M -bufsize 24M \
    -spatial-aq 1 -g 120 -c:a copy -video_track_timescale 90000 -movflags +faststart \
    "$OUT/letsplay-1080p.mp4.part.mp4"
  mv "$OUT/letsplay-1080p.mp4.part.mp4" "$OUT/letsplay-1080p.mp4"
fi

echo "==> commentary.m4a, subtitles.vtt, index.html"
ffmpeg -hide_banner -loglevel error -y -i "$SRC" -map 0:a:1 -c copy "$OUT/commentary.m4a"
ffmpeg -hide_banner -loglevel error -y -i "$SESSION/letsplay-cut.srt" "$OUT/subtitles.vtt"
sed -i -E 's/^\[[a-z_]+\] //' "$OUT/subtitles.vtt"
install -m 644 "$ROOT/site/index.html" "$OUT/index.html"
ls -la "$OUT"
