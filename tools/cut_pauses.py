#!/usr/bin/env python3
"""cut_pauses - compress the "thinking" freezes out of the let's-play video.

  cut_pauses.py events.jsonl video.mp4 --offset 415 [--overrides o.json]
                [--out cut.mp4] [--map cut-map.json] [--srt cut.srt] [--run]

While the AI was thinking, dbhd froze the game with SIGSTOP and the recorder kept
capturing a still frame with silence. This script takes the freeze/thaw events from
the event log (the source of truth, not image analysis: a still menu while the game
runs is not a freeze), maps them onto the video (position = t - t0 - offset, t0 = last
record_start, plus a small measured capture lag) and compresses every freeze longer
than --min-freeze seconds to

    keep = max(--min-keep, sum of reading times of the subtitle cues said in it)
    reading time = max(--min, len(text) / --cps)      (same rule as make_srt.py)
                   or, with --durations, at least the spoken length + --speech-pad

The kept part is the start of the frozen frame; the rest of the freeze is cut, so the
video jumps straight to the thaw. Gameplay between freezes is untouched.

Outputs:
  --map   JSON with the keep segments, every freeze and every retimed cue
  --srt   the subtitles retimed through the cut (cues said inside a freeze are packed
          from the start of that freeze's kept frame, so each still shows the same frame)
  prints  the ffmpeg command (single run: select/aselect + setpts/asetpts, NVENC);
          --run executes it.
"""
import argparse
import bisect
import json
import shlex
import subprocess
import sys

ap = argparse.ArgumentParser()
ap.add_argument("events")
ap.add_argument("video", help="the trimmed video the offset refers to (letsplay.mp4)")
ap.add_argument("--offset", type=float, default=0.0, help="seconds trimmed off the raw recording")
ap.add_argument("--overrides", help="make_srt.py overrides {say index: text}")
ap.add_argument("--out", help="output video")
ap.add_argument("--map", help="write the cut map JSON here")
ap.add_argument("--srt", help="write retimed subtitles here")
ap.add_argument("--lag-start", type=float, default=0.20,
                help="capture lag: a freeze event shows up this much later in the video")
ap.add_argument("--lag-end", type=float, default=0.15,
                help="the frozen frame lasts at least this long after a thaw event")
ap.add_argument("--min-freeze", type=float, default=2.0, help="leave freezes this short alone")
ap.add_argument("--min-keep", type=float, default=1.0, help="minimum still time kept per freeze")
ap.add_argument("--min", type=float, default=4.0, help="subtitle minimum seconds (make_srt)")
ap.add_argument("--cps", type=float, default=17.0, help="subtitle reading speed (make_srt)")
ap.add_argument("--durations", help="voiceover.py durations.json {say index: spoken seconds}; "
                "freezes then keep at least the spoken length of their lines")
ap.add_argument("--speech-pad", type=float, default=0.5,
                help="silence after each spoken line (with --durations)")
ap.add_argument("--cq", type=int, default=21)
ap.add_argument("--codec", default="h264_nvenc")
ap.add_argument("--run", action="store_true", help="run ffmpeg instead of only printing it")
a = ap.parse_args()

R = lambda x: round(x, 3)  # everything (map, filter, srt) uses the same ms-rounded values

# ------------------------------------------------------------------ inputs
dur_in = float(subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video],
    capture_output=True, text=True, check=True).stdout)
ev = [json.loads(line) for line in open(a.events)]
t0 = [e["t"] for e in ev if e["kind"] == "record_start"][-1]
over = json.load(open(a.overrides)) if a.overrides else {}
spoken = json.load(open(a.durations)) if a.durations else {}
pos = lambda t: t - t0 - a.offset

# freezes: first effective freeze .. next thaw (a do --nothaw can log a second freeze
# without a thaw in between; a freeze with no pids froze nothing)
freezes, cur, say_i, cues = [], None, 0, []
for e in ev:
    if e["t"] < t0:
        continue
    k = e["kind"]
    if k == "freeze" and e.get("pids") and cur is None:
        cur = {"event_start": pos(e["t"]), "cues": []}
    elif k == "thaw" and cur is not None:
        cur["event_end"] = pos(e["t"])
        if cur["event_end"] + a.lag_end > 0:  # skip freezes in the trimmed-off part
            freezes.append(cur)
        cur = None
    elif k == "say":
        i = say_i
        say_i += 1
        start = pos(e["t"])
        if start < 0:  # trimmed away, as in make_srt.py
            continue
        text = over.get(str(i), e["text"])
        read = max(a.min, len(text) / a.cps)
        if str(i) in spoken:  # a voice-over line must fit before the game moves on
            read = max(read, spoken[str(i)] + a.speech_pad)
        cue = {"say_index": i, "src_start": start, "read": read,
               "text": f"[{e.get('tag') or 'note'}] {text}", "freeze": None}
        if cur is not None:
            cue["freeze"] = len(freezes)
            cur["cues"].append(len(cues))
        cues.append(cue)
if cur is not None:  # still frozen when recording stopped
    cur["event_end"] = pos(ev[-1]["t"])
    freezes.append(cur)

# ------------------------------------------------------------------ keep segments
cuts = []
for i, f in enumerate(freezes):
    f["index"] = i
    f["vis_start"] = R(min(max(f["event_start"] + a.lag_start, 0.0), dur_in))
    f["vis_end"] = R(min(max(f["event_end"] + a.lag_end, 0.0), dur_in))
    f["read"] = sum(cues[c]["read"] for c in f["cues"])
    f["keep"] = R(max(a.min_keep, f["read"]))
    f["cut"] = None
    long_enough = f["event_end"] - f["event_start"] > a.min_freeze
    if long_enough and f["vis_end"] - f["vis_start"] > f["keep"] + 0.001:
        f["cut"] = [R(f["vis_start"] + f["keep"]), f["vis_end"]]
        cuts.append(f)
    # with --durations, a freeze too short for its spoken lines is held longer: every
    # later frame is delayed, so the (VFR) frozen frame simply stays up longer
    f["hold"] = 0.0
    if a.durations and f["cues"] and f["vis_end"] - f["vis_start"] + 0.001 < f["keep"]:
        f["hold"] = R(f["keep"] - (f["vis_end"] - f["vis_start"]))
holds = [f for f in freezes if f["hold"]]
# a hold at the very end has no later frames to delay: it is padded with tpad/apad
tail = R(sum(f["hold"] for f in holds if f["vis_end"] >= dur_in - 0.001))

keep, prev = [], 0.0
for f in cuts:
    keep.append([prev, f["cut"][0]])
    prev = f["cut"][1]
if prev < dur_in:
    keep.append([prev, R(dur_in)])
keep = [k for k in keep if k[1] - k[0] > 0.0005]
out_at, acc = [], 0.0
for s, e in keep:
    out_at.append(R(acc))
    acc += e - s
dur_out = R(acc + sum(f["hold"] for f in holds))
starts = [s for s, _ in keep]


def map_time(t):
    """Source time -> cut time. A time inside a cut maps to the start of that freeze's
    kept frame (the same still image)."""
    for f in cuts:
        if f["cut"][0] < t < f["cut"][1]:
            return map_time(f["vis_start"])
    i = max(bisect.bisect_right(starts, t) - 1, 0)
    s, e = keep[i]
    return R(out_at[i] + min(max(t - s, 0.0), e - s)
             + sum(f["hold"] for f in holds if f["vis_end"] <= t))


for f in freezes:
    f["out_start"] = map_time(f["vis_start"])
# cues said during a compressed or held freeze: packed from the start of its still frame
for c in cues:
    if c["freeze"] is not None and (freezes[c["freeze"]]["cut"] is not None
                                    or freezes[c["freeze"]]["hold"]):
        f = freezes[c["freeze"]]
        before = sum(cues[j]["read"] for j in f["cues"] if j < cues.index(c))
        c["out_start"] = R(f["out_start"] + before)
    else:
        c["out_start"] = map_time(c["src_start"])
for c, n in zip(cues, cues[1:] + [None]):  # make_srt: never overlap the next line
    c["out_end"] = R(c["out_start"] + c["read"])
    if n is not None:
        c["out_end"] = R(min(c["out_end"], n["out_start"] - 0.05))

ncut = len(cuts)
print(f"{len(freezes)} freezes, {ncut} compressed, {len(holds)} held longer "
      f"(+{sum(f['hold'] for f in holds):.1f} s); {dur_in:.2f} s -> {dur_out:.2f} s "
      f"({dur_in - dur_out:.1f} s of still frame removed); {len(cues)} cues", file=sys.stderr)

# ------------------------------------------------------------------ outputs
if a.map:
    with open(a.map, "w") as fh:
        json.dump({
            "source": a.video, "offset": a.offset, "t0": t0,
            "lag_start": a.lag_start, "lag_end": a.lag_end,
            "min_freeze": a.min_freeze, "min_keep": a.min_keep, "cps": a.cps, "min": a.min,
            "durations": a.durations, "speech_pad": a.speech_pad,
            "duration_in": R(dur_in), "duration_out": dur_out,
            "keep": [{"src": k, "out": o} for k, o in zip(keep, out_at)],
            "freezes": [{x: f[x] for x in ("index", "event_start", "event_end", "vis_start",
                                           "vis_end", "read", "keep", "cut", "hold", "out_start",
                                           "cues")}
                        for f in freezes],
            "cues": [{x: c[x] for x in ("say_index", "src_start", "freeze", "out_start",
                                        "out_end", "text")} for c in cues],
        }, fh, indent=1)


def ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


if a.srt:
    with open(a.srt, "w") as fh:
        for n, c in enumerate(cues, 1):
            fh.write(f"{n}\n{ts(c['out_start'])} --> {ts(c['out_end'])}\n{c['text']}\n\n")

def balanced_sum(terms):
    """a+b+c+... as a balanced tree: ffmpeg's expression parser rejects deep chains
    (somewhere between 50 and 100 terms), a balanced tree is only log2(n) deep."""
    if not terms:
        return "0"
    if len(terms) == 1:
        return terms[0]
    m = len(terms) // 2
    return f"({balanced_sum(terms[:m])}+{balanced_sum(terms[m:])})"


if a.out:
    sel = balanced_sum([f"gte(t,{s:.3f})*lt(t,{e:.3f})" for s, e in keep])
    shift = balanced_sum([f"{f['cut'][1] - f['cut'][0]:.3f}*gte(T,{f['cut'][1]:.3f})" for f in cuts]
                         + [f"(0-{f['hold']:.3f})*gte(T,{f['vis_end']:.3f})" for f in holds
                            if f["vis_end"] < dur_in - 0.001])
    vpad = f",tpad=stop_mode=clone:stop_duration={tail:.3f}" if tail else ""
    apad = f",apad=pad_dur={tail:.3f}" if tail else ""
    graph = (
        # video stays on the GPU; the first kept frame is pinned to 0 (the source's video
        # starts ~1 s after its audio, on a frozen frame)
        f"[0:v]select='{sel}',setpts='if(eq(N,0),0,PTS-({shift})/TB)'{vpad}[v];"
        # audio in 10 ms frames so cuts land within 10 ms; pts carry the sync,
        # aresample fills/trims the sub-frame remainders at each cut
        f"[0:a]asetnsamples=n=480:p=0,aselect='{sel}',asetpts='PTS-({shift})/TB',"
        f"aresample=async=1000:min_hard_comp=0.01:first_pts=0{apad}[a]"
    )
    cmd = ["ffmpeg", "-hide_banner", "-y", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda",
           "-i", a.video, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
           "-fps_mode", "passthrough",
           "-c:v", a.codec, "-preset", "p6", "-tune", "hq", "-profile:v", "high" if "h264" in a.codec else "main",
           "-rc", "vbr", "-cq", str(a.cq), "-b:v", "0", "-maxrate", "80M", "-bufsize", "160M",
           "-spatial-aq", "1", "-g", "120",
           "-c:a", "aac", "-b:a", "192k",
           "-video_track_timescale", "90000", "-movflags", "+faststart", a.out]
    if a.run:
        sys.exit(subprocess.call(cmd))
    print(shlex.join(cmd))
