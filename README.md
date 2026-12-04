<img src="assets/icon.svg" width="64" height="64" alt="">

# Claude plays Detroit: Become Human (demo)

A small toolkit that lets Claude play a console-style game on Linux. It looks at the screen, freezes the game while thinking, then acts through a virtual gamepad. Every play session is recorded and turned into a let's-play video with spoken commentary.

Session 001 played the free Steam demo ("The Hostage", appid 1224230) to the ending *Connor leapt for Emma and fell*. The write-up is in [recordings/session_001/transcript.md](recordings/session_001/transcript.md). The video is published at https://gameplay.putput.download/ (password protected).

## Pipeline

1. **Play.** `tools/session start` launches the demo, `dbhd.py` (virtual pad, freeze/thaw) and `recorder.py` (screen and audio). `dbh` plays: it acts, then shows keyframes and subtitle lines from the run. Its `say` command logs commentary. `tools/session stop` finalises the recording.
2. **Subtitles.** `make_srt.py` turns the logged `say` lines into an `.srt`.
3. **Voice.** `voiceover.py synth` speaks every line with a local TTS voice.
4. **Cut.** `cut_pauses.py` compresses the thinking freezes. It keeps each still frame up for as long as its line is spoken, then retimes the subtitles.
5. **Mux.** `voiceover.py mux` adds the voice as a second audio track.
6. **Publish.** `site/build.sh` makes the 1080p web player files and `site/deploy-macmini.sh` copies them to the Mac mini.

## Tools (`tools/`)

| File | What it does |
|---|---|
| `dbhd.py` | Input daemon. Creates a virtual Xbox 360 pad, keyboard and tablet via uinput, answers force-feedback requests (without this the game stalls), and freezes or thaws the game with SIGSTOP/SIGCONT. Listens on `$XDG_RUNTIME_DIR/dbhd.sock`. |
| `recorder.py` | Captures the screen through the xdg-desktop-portal ScreenCast (the restore token skips the dialog on later runs). Writes NVENC H.264 plus desktop audio to MPEG-TS, and drops 10 fps 1080p JPEG frames for the model to look at. |
| `session` | `start [NNN]` / `status` / `stop`: one command to launch the game, `dbhd` and the recorder for a new `recordings/session_NNN`, detached; `stop` finalises the video and saves the event log. |
| `dbh` | Client CLI: `do "<script>" --run S`, `look [--at S] [--crop …]`, `say "commentary" --tag T`, `freeze`, `thaw`, `shot`. After each run it shows the newest frame, a keyframe sheet and a subtitle strip. |
| `dbhframes.py` | Picks what the model sees from the 10 fps frame ring: keyframes by change detection (global and per region, spread over time) and every distinct subtitle line. |
| `make_srt.py` | Turns the event log's `say` lines into an `.srt` file (supports an offset for trimmed video and per-line overrides). |
| `cut_pauses.py` | Compresses the thinking freezes out of the video using the event log's freeze/thaw events, retimes the subtitles and writes a cut map. With `--durations`, each freeze stays up long enough for its spoken commentary. |
| `voiceover.py` | `synth` speaks every commentary line locally with Kokoro TTS. `mux` places the clips by the cut map and adds them to the cut video as a second, voice-only audio track. |
| `env.sh` | Sets `DBH_STATE` and adds `tools/` to `PATH`. |

Script syntax for `dbh do`:

- `A` tap a button, `A:400` hold it for 400 ms
- `hold X` / `release X`, `mash A 10`
- `L up 1500 0.8` push a stick (direction or degrees, duration in ms, magnitude)
- `wait 300`

## Rebuilding session 001's video

```bash
S=recordings/session_001
# one-time: TTS venv + Kokoro model files (model-files-v1.0 from github.com/thewh1teagle/kokoro-onnx/releases)
python3 -m venv ~/.cache/dbh/venv && ~/.cache/dbh/venv/bin/pip install kokoro-onnx soundfile
PY=~/.cache/dbh/venv/bin/python M=~/.cache/dbh/kokoro

$PY tools/voiceover.py synth $S/session-events.jsonl $S/voiceover-clips --overrides $S/commentary-overrides.json \
    --model $M/kokoro-v1.0.onnx --voices $M/voices-v1.0.bin
python3 tools/cut_pauses.py $S/session-events.jsonl $S/letsplay.mp4 --offset 415 \
    --overrides $S/commentary-overrides.json --durations $S/voiceover-clips/durations.json \
    --map $S/cut-map.json --srt $S/letsplay-cut.srt --out /tmp/cut.mp4 --run       # ~12 min on NVENC
$PY tools/voiceover.py mux $S/cut-map.json $S/voiceover-clips /tmp/cut.mp4 $S/letsplay-cut.mp4
site/build.sh && site/deploy-macmini.sh
```

`letsplay.mp4` itself is `letsplay-raw.ts` trimmed with `ffmpeg -ss 415 -c copy`. Session 000 is in those first 415 s.

## Layout

- `tools/` contains the play and post-production scripts.
- `recordings/session_NNN/` holds one folder per session. See [recordings/README.md](recordings/README.md). Videos and audio aren't tracked in git.
- `playbook/` holds per-level knowledge (controls, clue locations, what earlier runs missed). Read it before a run and update it after.
- `session_NNN_instructions.md` files are the user's goals and hints for a run.
- `site/` is the web player (`index.html`), its build script and the Mac mini deploy script.
- `AGENTS.md` has notes for coding agents working in this repo.

## License

Licensed under the [EUPL-1.2](LICENSE) (European Union Public Licence v. 1.2), covering the code, docs and transcripts in this repository.

*Detroit: Become Human* and its footage, audio and subtitles belong to Quantic Dream and Sony Interactive Entertainment. They are not covered by this licence.
