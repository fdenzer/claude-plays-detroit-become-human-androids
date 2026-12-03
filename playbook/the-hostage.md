# Playbook: "The Hostage" (Detroit: Become Human demo)

What earlier sessions learned about this level. Read it before a new run. Add to it after each session: what worked, what was missed, what the controls really do. Session write-ups are in `recordings/session_NNN/transcript.md`.

## Setup

- Steam demo, appid 1224230. `tools/session start` launches it if it isn't running.
- In the main menu, check that difficulty (QTE) is **Story** and that **subtitles are on**. The user has set both before, so verify them; don't change other settings.
- The run starts in the elevator. Connor (an android negotiator) arrives at a penthouse where the household android, Daniel (PL600), holds nine-year-old Emma at gunpoint on the terrace. The odds of success (top left) start around 36–48 % and rise with every clue. **Time spent walking lowers them**, but thinking while frozen costs nothing.

## Controls (virtual Xbox pad, as session 001 used them)

| Input | Effect |
|---|---|
| Left stick | Walk, relative to the current camera. **Camera cuts flip what "up" means**; re-check after every cut |
| Right stick | Look around / rotate the camera; also the gestures of QTEs and prompts |
| `A` (hold ~250 ms) | Interact, pick a dialogue option at the bottom |
| `X` / `Y` / `B` (held) | The other dialogue options or prompt buttons, as shown on screen. `B` leaves a mode |
| `RT` (hold) | Mind palace: time stops, objectives and clue markers appear. In a reconstruction: scrub forward |
| `LT` (hold) | In a reconstruction: scrub backward |
| `RB` | Switch camera angle |

Session 001 used dialogue holds like `A:250`. In the reconstruction it used scrubs like `RT:1500` and `LT:1200`, camera turns like `R 135 500 0.6`, then `Y:2400` and finally `B`.

## The apartment: what session 001 found

| Clue | Where | Effect |
|---|---|---|
| Family photo: the names John, Caroline, Emma | Early on, first rooms (exact spot not logged) | Emma has a name |
| Ask Captain Allen | Objective "Find Captain Allen" leads to him; a dialogue choice | Asked for the deviant's name, then its emotional shock |
| Fish on the floor (save or leave) | By the smashed aquarium in the hall | No effect on the mission |
| Empty gun case | Closet in Emma's room | The deviant took the father's gun |
| Emma's home video: Daniel is her friend | Emma's room (device not logged) | Odds 56 %, unlocks the dialogue option **[EMMA AND YOU]** on the terrace |
| **Reconstruction of John Phillips' death** | Body in the living room | Scrubbable wireframe replay (LT/RT). He was holding something when shot |
| Child's shoe with blood | By the terrace door | "Hostage could be wounded" |
| Blue blood, PL600 | Floor, on the way to the terrace | Daniel is wounded |
| Police pistol (optional) | Under the dining table | Session 001 deliberately left it |

**Missed in session 001:** the **father's tablet**, plus one locked option in Daniel's "demands" wheel on the terrace, which probably needed a missed clue. Session 001 gave up on the tablet after fumbling around furniture while the odds slipped from 59 to 56 %.

## The father's tablet (focus of session 002)

The user's hint, verbatim:

> it is found in the scene that can be skipped forward/backward in time, where it lands at the floor in a corner. the camera has to look at it and the timestamp of the event recording that was restored after scanning all four clues has to be right.

How it fits what session 001 saw:
- **The scene** is the reconstruction of the father's death (the body in the living room). Its timeline bar shows `RECONSTRUCT COMPLETED`, an `EVENTS ANALYZED n/n` counter and a time like `02:793` above the bar.
- **Read the HUD.** It is small: use `dbh look --at S --crop 0.05,0.75,0.9,0.2` for the bar at full size.
- **Scan everything first.** The event recording is only complete once all its clues are analysed ("all four clues").
- **Find the tablet.** Scrub with `LT`/`RT` to the moment the tablet hits the floor in a corner, then turn the camera with the right stick until it's in view. It only counts when both the time and the view are right.
- Expect a clue notification once it registers. The subtitle strip and keyframe sheet in `dbh do` catch such popups.
- **Afterwards**, check whether new dialogue options open on the terrace, especially the locked one in the demands wheel.

## Terrace (negotiation): what session 001 chose

NAME → EMPATHIZE → [EMMA AND YOU] → SYMPATHETIC → examined and saved the wounded officer (IGNORE Daniel's threat, −5 %) → talked to Emma → ACCEPT sending the helicopter away (+10 %) → TRUST → COMPROMISE → TRUTH. Odds went 36 → 69 %, then the final TRUTH dropped them to 51 %.

Ending: *Connor leapt for Emma and fell*, with Emma and the officer saved. A new run may choose differently; say why in the commentary.

## Perception notes

- `dbh do` shows the newest frame, a keyframe sheet (frames where something changed, with time offsets) and a strip of every subtitle line from the run window. The recorder samples 10 frames per second, so short popups and lines are caught.
- For reading HUD text, crop a full-size frame with `dbh look --at S --crop …`.
- Keep runs short (1–4 s) while walking: camera cuts are easier to follow, and fewer odds are lost to wandering.
