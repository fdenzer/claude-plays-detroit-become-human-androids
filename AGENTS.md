# AGENTS.md

Notes for coding agents (Claude Code reads this through `CLAUDE.md`). [README.md](README.md) covers what the tools do and how to rebuild a video. This file covers how to play and how to work in the repo without repeating old mistakes.

## Machine

- Linux PC: KDE Plasma 6 on Wayland at 4K with 1.45 scaling, NVIDIA RTX 4060 Ti (NVENC), CachyOS.
- The game runs under Steam with Proton Experimental, as an XWayland window.
- The user plays on this PC. Assume the game, the desktop and the GPU are shared with them: don't kill processes you didn't start.

## Starting a new run

The user starts a run with a message like "start another run of the detroit: become human demo …", often from a file such as `session_NNN_instructions.md` in the repo root. Then:

1. **Read first:**
   - the instructions, which carry the goals and hints for this run
   - [playbook/the-hostage.md](playbook/the-hostage.md): controls, clue locations and what earlier runs missed
   - the previous `recordings/session_NNN/transcript.md`
2. **Launch** in the main project folder (`~/.t3/projects/claude-plays-detroit-become-human-androids`), **never in a T3/git worktree**. Videos are gitignored, so their only copy is on disk, and a worktree's folder can be deleted with everything in it. A worktree gains nothing anyway: there is only one game, one GPU and one pad. `tools/session start` refuses to run in a worktree. Create the run's branch in the main folder if one is wanted. Then run `tools/session start`. It creates the next `recordings/session_NNN/` and starts the demo through Steam if it isn't running. Then it starts `dbhd` (virtual pad, freeze/thaw) and the recorder. Steam, `dbhd` and the recorder each run in their **own systemd scope** (`systemd-run --user --scope`), so a harness restart can't kill them (see the gotcha below; `setsid` alone is not enough).
   - If no portal token is saved, KDE shows a screen-share dialog. Look at it with `tools/dbh shot` and confirm it with the virtual pointer (`tools/dbh do "click X Y" --run 0 --noimg`, coordinates as fractions of the screen). The token is then saved, so later runs skip the dialog.
3. **Main menu:** check Story difficulty and subtitles on, then start "The Hostage". The menu flow was not logged in session 001; find it by looking.
4. **Play** with the loop below. Follow the instructions' focus, and keep commenting with `dbh say`: every choice, every clue, and how it feels.
5. **Finish** with `tools/session stop`. It finalises the video, thaws the game and copies the event log into the session folder.
6. **Post-production**, following the README pipeline:
   - work out the trim offset (where the clean run starts in `letsplay-raw.ts`) and write `letsplay.mp4`
   - subtitles, voice-over, cut, mux
   - write `transcript.md` (paraphrase game dialogue)
   - add a row to `recordings/README.md`
   - update the playbook with what this run learned
7. **Ask before** publishing to the website, replacing the session 001 video there, or committing.

## Playing a session

The loop:

- `dbh look` shows the current frame.
- Think while the game is frozen.
- `dbh do "<script>" --run S` thaws the game, plays the script, lets it run S seconds and freezes again. It then shows what happened, sampled from frames taken 10 times a second:
  - the newest frame
  - a **keyframe sheet**: up to 9 frames where something changed (cuts, popups, prompts), each labelled with its offset
  - a **subtitle strip**: every subtitle line shown in that window, readable
- `dbh look --at S [--crop x,y,w,h]` shows any frame of the last run at full size, for small HUD text such as the reconstruction timeline.
- `dbh say "…" --tag choice|clue|feeling|thought` logs commentary. That log becomes the subtitles, the voice-over and the transcript.

Keep `--run` short (1–4 s) while walking or in dialogue. If there are more than 16 subtitle lines, the middle ones are dropped (dbh says so).

`tools/session status` shows whether the game, `dbhd` and the recorder are alive and whether the game is frozen. Session 000 was a failed controller trial, see `recordings/README.md`.

## One heavy thing at a time

This PC is also the voice PC (Whisper, Ollama, 172.16.0.123). **Never run speech-to-text, LLMs or other heavy tools while the game is rendering.** Use them only while the game is frozen (SIGSTOP) or closed, e.g. in post-production. The 4K NVENC encodes come after the session too.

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
- **T3 Code restarts kill everything in the agent's systemd unit, `setsid` or not.** `setsid nohup … &` only leaves the process group, not the cgroup. In session 002 a restart at 21:32:58 took Steam, the game, `dbhd` and the recorder down mid-level, and the game could not be resumed (the recording was finalised cleanly, but `tools/session stop` never ran). Start long-lived things in their own scope: `systemd-run --user --scope --quiet --unit=<name> <command> &`. `tools/session start` does this. For long encodes (~12 min at 4K) do the same and add a done-marker file, then wait on the marker.
- **After a restart, check before acting.** `tools/session status`, then `~/.cache/dbh/dbhd.log` and `journalctl --user --since <time>`. If the game is gone, the demo has no mid-level save: replay the level in a new session folder. Copy `~/.cache/dbh/events.jsonl` into the lost session's folder as `session-events.jsonl` (the next `start` moves it away) and `tools/session stop` has to be skipped.
- **Hosting is on the Mac mini.** Public sites belong on the Mac mini (`ssh anoc@athenes-mac-mini.local`, 24/7, shared Cloudflare tunnel `mainz-dashboard`), not this PC. This PC's own Cloudflare tunnel stalled on about 1 in 10 range requests. Test locally first: `gameplay-web` (podman quadlet, Caddy) serves `~/.local/share/gameplay-site/www` on `127.0.0.1:8090`.
- **Mac mini deploy.** Copy with `scp`, not rsync: macOS' openrsync doesn't speak this PC's rsync protocol. The server, LaunchAgent `de.mainz.gameplay` (:8098), tunnel route and status page entry live in the Mac mini's status repo `~/git/abfahrtzeiten-muell-wetter-und-wetterstation` (`infra/gameplay.sh`; read its CLAUDE.md). That repo is deployed from the MacBook by fast-forward pushes, so don't commit there from the Mac mini: hand over a patch.
- **HTML5 audio tracks.** Only Safari can switch audio tracks inside one MP4. That's why `site/index.html` plays the commentary as a separate `commentary.m4a`, kept in sync with the video by JS, with independent volume sliders.

## Logbook

One row per session. Update it at the end of each run; the details belong in `recordings/session_NNN/transcript.md` and [recordings/README.md](recordings/README.md).

| Session | Model | Instructions / focus | What happened |
|---|---|---|---|
| 000 | – | Controller trial | Failed: `dbhd` didn't answer force-feedback uploads, the game ran in slow motion. |
| 001 | Opus 5.5 (high) | Free play of the whole demo | Ending *Connor leapt for Emma and fell*. Missed the father's tablet and one locked terrace option. |
| 002 | Sonnet 5.5 (high) | `session_002_instructions.md`: look harder for the father's tablet | **Tablet found** (it is the second event of the father's reconstruction; recipe in the playbook). A harness restart then killed the game, `dbhd` and the recorder before the terrace. The 3.0 GB clip up to the tablet is in `recordings/session_002/`. |
| 003 | Sonnet 5.5 (high) | `session_003_instructions.md`: session 002's script (the tablet) **plus play until the end of the demo is reached**, flowchart included | In progress. Same model as session 002. The launcher now survives restarts. |
| 004 | (planned) | `session_004_instructions.md`: the "meta game" run, with hints about retrieving the android and a hidden public-opinion gauge | Not started. This file was `session_003_instructions.md` until session 003 was re-planned. |

## Conventions

- **Language:** code, comments and docs in English.
- **Commits:** Conventional Commits (`feat(tools): …`, `docs: …`). Commit only when asked.
- **Never commit:** videos, captures, WAVs (gitignored), or anything from `$DBH_STATE` (frames, portal restore token).
- **Tool scripts** are stdlib Python plus Pillow, python-evdev and GStreamer (system Python). `voiceover.py` runs in the venv `~/.cache/dbh/venv` (`kokoro-onnx`, `soundfile`). The Kokoro model files are in `~/.cache/dbh/kokoro/`.
