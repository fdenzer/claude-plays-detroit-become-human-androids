#!/usr/bin/env python3
"""voiceover - speak the commentary and add it to the cut video as a 2nd audio track.

Two steps, around cut_pauses.py:

  voiceover.py synth events.jsonl clips/ --overrides o.json --model kokoro-v1.0.onnx \\
               --voices voices-v1.0.bin [--voice af_heart] [--speed 1.1]
      Synthesises every `say` line (override text where given) locally with Kokoro TTS
      into clips/<say index>.wav and writes clips/durations.json {say index: seconds}.

  cut_pauses.py ... --durations clips/durations.json --map cut-map.json --run
      Re-cuts the video so each freeze stays on screen as long as its lines are spoken.

  voiceover.py mux cut-map.json clips/ cut.mp4 out.mp4 [--wav voice.wav]
      Places each clip at its cue's out_start from the map (pushing a line later only if
      the previous one is still talking) and muxes: track 1 = original game audio
      (stream copy, default), track 2 = voice only, no game sound. Video is stream-copied.

Needs `pip install kokoro-onnx soundfile` and the model files from
https://github.com/thewh1teagle/kokoro-onnx/releases (model-files-v1.0).
"""
import argparse
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf

ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("synth")
s.add_argument("events")
s.add_argument("clips")
s.add_argument("--overrides")
s.add_argument("--model", required=True)
s.add_argument("--voices", required=True)
s.add_argument("--voice", default="af_heart")
s.add_argument("--speed", type=float, default=1.1)
m = sub.add_parser("mux")
m.add_argument("map")
m.add_argument("clips")
m.add_argument("video")
m.add_argument("out")
m.add_argument("--wav", help="also keep the voice-only track here")
m.add_argument("--gap", type=float, default=0.2, help="min silence between lines")
a = ap.parse_args()

KEEP_CAPS = {"SWAT", "HUD", "OK", "PL600"}


def speakable(text):
    text = text.replace("->", " to ").replace("→", " to ")
    text = re.sub(r"\s*/\s*", ", ", text)  # option wheels: A / B / C
    text = re.sub(r"\b[A-Z][A-Z0-9]+\b",    # IGNORE -> ignore, so it isn't spelled out
                  lambda m: m.group(0) if m.group(0) in KEEP_CAPS else m.group(0).lower(), text)
    return re.sub(r"\s+", " ", text).strip()


def kokoro(model, voices):
    # libespeak-ng ignores data paths longer than 160 chars (falling back to a baked-in CI
    # path), and phonemizer resolves symlinks, so copy its data to a short temp dir.
    import atexit
    import shutil
    import tempfile

    import espeakng_loader
    from kokoro_onnx import Kokoro
    from kokoro_onnx.config import EspeakConfig

    tmp = tempfile.mkdtemp(prefix="espk", dir="/tmp")
    atexit.register(shutil.rmtree, tmp, True)
    data = os.path.join(tmp, "espeak-ng-data")
    shutil.copytree(espeakng_loader.get_data_path(), data)
    return Kokoro(model, voices, espeak_config=EspeakConfig(
        lib_path=espeakng_loader.get_library_path(), data_path=data))


if a.cmd == "synth":
    ev = [json.loads(line) for line in open(a.events)]
    t0 = [e["t"] for e in ev if e["kind"] == "record_start"][-1]
    says = [e for e in ev if e["kind"] == "say" and e["t"] >= t0]  # same indexing as make_srt
    over = json.load(open(a.overrides)) if a.overrides else {}
    os.makedirs(a.clips, exist_ok=True)
    tts = kokoro(a.model, a.voices)
    durations = {}
    for i, e in enumerate(says):
        text = speakable(over.get(str(i), e["text"]))
        audio, sr = tts.create(text, voice=a.voice, speed=a.speed, lang="en-us")
        sf.write(os.path.join(a.clips, f"{i}.wav"), audio, sr)
        durations[str(i)] = round(len(audio) / sr, 3)
        print(f"{i:3d}  {durations[str(i)]:5.1f}s  {text[:70]}", file=sys.stderr)
    with open(os.path.join(a.clips, "durations.json"), "w") as fh:
        json.dump(durations, fh, indent=1)
    sys.exit(0)

# ---------------------------------------------------------------- mux
cmap = json.load(open(a.map))
dur = float(subprocess.check_output(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video]))
placed, free_at, sr = [], 0.0, None
for c in cmap["cues"]:
    audio, sr = sf.read(os.path.join(a.clips, f"{c['say_index']}.wav"), dtype="float32")
    at = max(c["out_start"], free_at)
    placed.append((at, audio))
    if at - c["out_start"] > 0.05:
        print(f"say {c['say_index']}: pushed {at - c['out_start']:.2f}s later", file=sys.stderr)
    free_at = at + len(audio) / sr + a.gap
end = max(dur, free_at)
track = np.zeros(int(end * sr) + 1, dtype=np.float32)
for at, audio in placed:
    i0 = int(round(at * sr))
    track[i0:i0 + len(audio)] += audio
print(f"{len(placed)} lines; voice ends at {free_at - a.gap:.1f}s, video is {dur:.1f}s",
      file=sys.stderr)

wav = a.wav or a.out + ".voice.wav"
sf.write(wav, track, sr)
subprocess.run([
    "ffmpeg", "-y", "-v", "error", "-i", a.video, "-i", wav,
    "-map", "0:v", "-map", "0:a", "-map", "1:a",
    "-c:v", "copy", "-c:a:0", "copy",
    "-filter:a:1", "loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000,pan=stereo|c0=c0|c1=c0",
    "-c:a:1", "aac", "-b:a:1", "160k",
    "-metadata:s:a:0", "title=Game audio", "-metadata:s:a:0", "language=eng",
    "-metadata:s:a:1", "title=Commentary (voice-over only)", "-metadata:s:a:1", "language=eng",
    "-disposition:a:0", "default", "-disposition:a:1", "0",
    "-movflags", "+faststart", a.out,
], check=True)
print("->", a.out, file=sys.stderr)
