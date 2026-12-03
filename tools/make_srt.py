#!/usr/bin/env python3
"""make_srt - turn the dbh event log into subtitles for the let's-play video.

  make_srt.py events.jsonl out.srt [--offset SECONDS] [--overrides overrides.json]

Every `say` event becomes one subtitle, timed relative to the recorder's last
`record_start` minus --offset (use the same value you trimmed the video by).
--overrides is a JSON object {"<say index>": "replacement text"} for rewording
individual lines without touching the raw log. Lines that end up before 0 s
(i.e. in the trimmed part) are dropped.
"""
import argparse
import json

ap = argparse.ArgumentParser()
ap.add_argument("events")
ap.add_argument("out")
ap.add_argument("--offset", type=float, default=0.0)
ap.add_argument("--overrides")
ap.add_argument("--min", type=float, default=4.0, help="minimum seconds on screen")
ap.add_argument("--cps", type=float, default=17.0, help="reading speed, chars/second")
a = ap.parse_args()

ev = [json.loads(line) for line in open(a.events)]
t0 = [e["t"] for e in ev if e["kind"] == "record_start"][-1]
says = [e for e in ev if e["kind"] == "say" and e["t"] >= t0]
over = json.load(open(a.overrides)) if a.overrides else {}


def ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


cues = []
for i, e in enumerate(says):
    start = e["t"] - t0 - a.offset
    if start < 0:
        continue
    text = over.get(str(i), e["text"])
    dur = max(a.min, len(text) / a.cps)
    cues.append([start, start + dur, f"[{e.get('tag') or 'note'}] {text}"])
for cur, nxt in zip(cues, cues[1:]):  # never overlap the next line
    cur[1] = min(cur[1], nxt[0] - 0.05)

with open(a.out, "w") as f:
    for n, (s, e, text) in enumerate(cues, 1):
        f.write(f"{n}\n{ts(s)} --> {ts(e)}\n{text}\n\n")
print(f"{len(cues)} cues -> {a.out}")
