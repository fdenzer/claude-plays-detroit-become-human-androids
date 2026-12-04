# Recording sessions

One folder per play session. Videos, captures and audio (`*.mp4`, `*.ts`, `*.mkv`, `*.wav`) stay local and are not in git; everything else is.

| Session | Date | What happened |
|---|---|---|
| `session_000` | 2026-12-03 | Short technical trial, no folder of its own. The virtual controller failed: `dbhd` didn't answer the game's force-feedback (rumble) uploads, so the game stalled into slow motion. The only footage left is the first 415 s of `session_001/letsplay-raw.ts`, which every other `session_001` video trims off. |
| `session_001` | 2026-12-03 | The full demo, "The Hostage", played on Story difficulty after the controller fix. Ending: *Connor leapt for Emma and fell* (Emma and the officer survive). |
| `session_002` | 2026-12-03 | Sonnet 5.5, focus on the father's tablet. **Found it**: it is the second event of the father's reconstruction (see the playbook). A harness restart killed the game right afterwards, before the terrace, so there is no ending. `letsplay-raw.ts` (3.0 GB, finalised) and `session-events.jsonl` (copied by hand; `tools/session stop` never ran) cover the run up to the tablet. No post-production yet. Session 003 replays it to the end. |

## session_001

| File | What it is |
|---|---|
| `transcript.md` | The let's-play write-up: every choice, why, and a reflection. Timestamps refer to `letsplay-cut.mp4` |
| `letsplay-cut.mp4` | **Main video** (35:35, 4K). Thinking pauses compressed so each still frame stays up as long as its commentary is spoken. Audio track 1 = game, track 2 = spoken commentary only |
| `letsplay-cut.srt` | Commentary subtitles for `letsplay-cut.mp4` |
| `cut-map.json` | How the cut was made: kept segments, every freeze, held freezes, retimed cues |
| `voiceover-clips/` | One TTS clip per commentary line (`<say index>.wav`, local only) and `durations.json` (in git), which sizes the pauses |
| `letsplay.mp4`, `letsplay.srt` | The uncut run (1:10:30) with every thinking pause in real time, and its subtitles |
| `letsplay-raw.ts` | The untrimmed capture (10.7 GB), including session 000 at the start |
| `session-events.jsonl` | Raw event log: every input burst, freeze/thaw and comment |
| `commentary-overrides.json` | Paraphrased rewordings of lines that quoted game dialogue, by say index |

Published at https://gameplay.putput.download/ (password protected) as a 1080p player; see `site/`.
