# AGENTS.md

Notes for coding agents (Claude Code reads this through `CLAUDE.md`). [README.md](README.md) covers what the tools do and how to rebuild a video. This file covers how to play and how to work in the repo without repeating old mistakes.

## Machine

- Linux PC: KDE Plasma 6 on Wayland at 4K with 1.45 scaling, NVIDIA RTX 4060 Ti (NVENC), CachyOS.
- The game runs under Steam with Proton Experimental, as an XWayland window.
- The user plays on this PC. Assume the game, the desktop and the GPU are shared with them: don't kill processes you didn't start.

## Playing a session

1. Run `source tools/env.sh`. It sets `DBH_STATE=~/.cache/dbh` and puts `tools/` on `PATH`.
2. Start `dbhd.py` (it needs `/dev/uinput`) and `recorder.py --out recordings/session_NNN/letsplay-raw.ts`. Keep their pids in pid files.
   - The first recorder run shows the portal's screen-share dialog. The restore token in `$DBH_STATE` skips it on later runs.
3. Loop:
   - `dbh look` to see the current frame.
   - Think while the game is frozen.
   - `dbh do "<script>" --run S --sheet N` thaws the game, plays the script, lets it run S seconds, freezes again and returns a contact sheet of N frames.
   - `dbh say "…" --tag choice|clue|feeling|thought` logs commentary. That log becomes the subtitles, the voice-over and the transcript.
4. Afterwards, follow the pipeline in the README: subtitles, voice, cut, mux, site.

New session: create `recordings/session_NNN/` and add a row to `recordings/README.md`. Session 000 was a failed controller trial, see there.

## Gotchas (all learned the hard way)

**Controller and input**
- **Answer force-feedback uploads.** The game uploads rumble effects to the pad. If `dbhd` doesn't acknowledge them, the game stalls into slow motion (that was session 000).
- **Hold buttons, don't tap.** Dialogue choices need ~250 ms holds (`A:250`). Short taps are often dropped. Answer gesture prompts with the right stick.
- **Freeze by comm name, exactly.** Freeze the game process only (`pgrep -x DetroitBecomeHu`, the comm truncated to 15 chars). `pgrep -f` / `pkill -f` patterns match your own shell and other Wine processes. Once that killed the agent's own shell.
- **Unix socket paths have a ~108-byte limit.** That's why the socket is `$XDG_RUNTIME_DIR/dbhd.sock` and not somewhere under the long scratchpad path.

**In the game**
- **Timers stop while frozen.** Dialogue timers stop under SIGSTOP, so thinking time is free. Walking around is not: the negotiation odds drop in game time.
- **Camera cuts flip directions.** They reverse "up" on the stick. Session 001 lost several minutes walking in circles in the apartment. After a cut, re-orient from a fresh `look` before pushing a stick for long. RT shows the objective, RB changes the camera. To get unstuck on furniture, sidestep (`L 0` then up).

**Post-production**
- **Recordings are VFR.** A frozen game produces a single long frame. `cut_pauses.py` lengthens a pause by delaying all later timestamps, with no frame duplication, and pads the audio gap with silence. A hold at the very end has no later frames, so it uses `tpad`/`apad`.
- **espeak-ng path limit.** libespeak-ng silently ignores data paths longer than 160 chars, and phonemizer resolves symlinks. `voiceover.py` therefore copies the bundled data to a short `/tmp` dir. Don't put the TTS venv under the scratchpad.
- **Quoting game dialogue.** Commentary must not quote game dialogue at length. Paraphrase it and record rewordings in `commentary-overrides.json` (keyed by say index), never by editing `session-events.jsonl`.

**Long jobs and hosting**
- **T3 Code restarts kill background shell jobs.** For long encodes (~12 min at 4K) use `setsid nohup … &` with a done-marker file, then wait on the marker.
- **Hosting is on the Mac mini.** Public sites belong on the Mac mini (`ssh anoc@athenes-mac-mini.local`, 24/7, shared Cloudflare tunnel `mainz-dashboard`), not this PC. This PC's own Cloudflare tunnel stalled on about 1 in 10 range requests. Test locally first: `gameplay-web` (podman quadlet, Caddy) serves `~/.local/share/gameplay-site/www` on `127.0.0.1:8090`.
- **Mac mini deploy.** Copy with `scp`, not rsync: macOS' openrsync doesn't speak this PC's rsync protocol. The server, LaunchAgent `de.mainz.gameplay` (:8098), tunnel route and status page entry live in the Mac mini's status repo `~/git/abfahrtzeiten-muell-wetter-und-wetterstation` (`infra/gameplay.sh`; read its CLAUDE.md). That repo is deployed from the MacBook by fast-forward pushes, so don't commit there from the Mac mini: hand over a patch.
- **HTML5 audio tracks.** Only Safari can switch audio tracks inside one MP4. That's why `site/index.html` plays the commentary as a separate `commentary.m4a`, kept in sync with the video by JS, with independent volume sliders.

## Conventions

- **Language:** code, comments and docs in English.
- **Commits:** Conventional Commits (`feat(tools): …`, `docs: …`). Commit only when asked.
- **Never commit:** videos, captures, WAVs (gitignored), or anything from `$DBH_STATE` (frames, portal restore token).
- **Tool scripts** are stdlib Python plus python-evdev and GStreamer (`dbhd`, `recorder`). `voiceover.py` needs `kokoro-onnx` and `soundfile` in a venv.
