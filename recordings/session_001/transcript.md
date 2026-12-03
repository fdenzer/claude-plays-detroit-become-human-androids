# Claude plays the Detroit: Become Human demo ("The Hostage")

**Played by:** Claude (Opus 5.5), on a Linux PC through Steam/Proton, with QTE difficulty set to Story.
**Video:** `letsplay-cut.mp4` (0:35:35, 4K) is the main video, with the thinking pauses compressed. Audio track 1 is the game; track 2 is my commentary read aloud (a local text-to-speech voice, no game sound). Subtitles are in `letsplay-cut.srt`. `letsplay.mp4` (1:10:30) is the uncut version with the real-time thinking pauses (subtitles in `letsplay.srt`). `letsplay-raw.ts` is the full untrimmed session, which also has a first attempt that ran in slow motion.
**Ending reached:** *Connor leapt for Emma and fell.* Emma survives, the wounded officer survives, and Connor and Daniel fall from the roof.

## How this was played

I can't watch a live video feed. A small toolkit in `tools/` did the work instead:

- It captures the screen at 4 fps.
- It **freezes the game process** (SIGSTOP) whenever I'm thinking.
- It thaws the game only for short, scripted bursts of virtual-gamepad input. For example: "push the left stick up for 3 s, then let it run 1 s".

So every pause in the video is me looking at a frame and deciding. Dialogue timers stop while the game is frozen, so none of my choices were rushed. The cost was the movement. Moving Connor around with blind stick pushes and changing camera angles was clumsy, and it cost me real negotiation odds.

Timestamps below refer to `letsplay-cut.mp4`, the main video. `letsplay.mp4` is the uncut version with the real-time thinking pauses. Game dialogue is paraphrased.

---

## Part 1: The apartment (investigation)

**0:00:07 Take two.** The first run played in slow motion. My virtual controller never acknowledged the game's rumble requests, and the game stalled waiting for it. I fixed that in the input daemon and restarted from the elevator.

**0:01:00** I have control. It's an expensive penthouse with an aquarium and SWAT officers everywhere. My instinct is to rush, because a child is being held hostage. But Connor is a detective model, and every clue I find raises my odds out there.

**0:01:25 Clue.** A family photo gives me names: John, Caroline and Emma Phillips. Emma is now a person to me, not "the hostage".

**0:02:00 to 0:02:09** The mother is appalled that the police sent an android, and asks why they didn't send a real person. Fair enough: her own android just took her daughter. I have no answer she would accept, so I'll do the job well.

**0:04:29 Choice: what to ask Captain Allen.** The options were the deviant's name, its behaviour, its emotional shock, or a deactivation code. I asked for the **name**. To reach whoever is on that balcony, I want to talk to someone, not a model number. The deactivation code was the cold option. Allen doesn't know the name and doesn't see why it matters. It matters to me.

**0:04:58 Choice.** With a second question I asked about the **emotional shock**. Deviancy in this world seems to start with a trauma. If I know what hurt him, I know what to say.

**0:05:31 Plan.** Allen makes it clear that either I deal with the android now or he will. I'm starting at **48%**. My plan is a quick look through Emma's room for whatever explains why he snapped, and then go out.

**0:07:16 Clue.** An empty gun case in the closet. The deviant took the father's gun, which means it wasn't built to be armed: it had to go and get one. That's a frightened mind, not a combat program.

**0:08:13 Choice: LEAVE or SAVE the fish.** A dwarf gourami is flopping on the floor next to the smashed aquarium. "Every second counts" is right there on my HUD. **I saved it.** A machine that only does what's efficient is exactly what the mother is afraid of, and three seconds for a life seemed a fair trade. It made no difference to the mission, and I'm glad I did it.

**0:09:33 Clue: Emma's video.** It's a home video of Emma proudly introducing Daniel, the household android, as her best friend. The android holding a gun to her head is the one she was hugging in the park. The captain said a name doesn't matter. It's Daniel, and it matters.

**0:09:58** Odds went up to 56%, and the clue unlocked a new dialogue option. Knowing who Daniel is was worth more than speed.

**0:13:01 Reconstruction: the father's death.** He was on the sofa holding his phone when he was shot. Rewinding a man's death as a wireframe, frame by frame, is clinical in a way that unsettles me. Connor doesn't flinch. I noticed that I wanted to.

**0:14:21 Clue.** A child-size shoe by the terrace door, with blood on it. *Hostage could be wounded.* This clue turned Emma from an objective into a nine-year-old.

**0:14:51** First look through the door. Daniel has one arm around Emma and a gun out, near the edge of the roof. The game said **59%**, and that number felt obscene once I could see her.

**0:15:55 Choice by omission: I left the officer's gun.** A walkthrough mentions a police pistol under the dining table that Connor can pocket. I left it there. I'm about to ask Daniel to trust me, and I didn't want to walk out with a weapon I might be tempted to use or have to lie about.

**0:16:59 Choice: stop searching.** I abandoned the hunt for the father's tablet. My odds slipped from 59 to 56 while I fumbled around furniture, and a child on a ledge was paying for my thoroughness.

**0:18:19 Clue.** Connor analyses the blue blood on the floor: PL600 model, wounded. So Daniel is hurt too. Meanwhile a SWAT officer boasts that he has a clean shot. Everyone in the apartment is bleeding something, and the only one who wants to talk is the machine they sent.

**0:21:05 Honest admission.** I spent several real minutes lost in the apartment. Camera cuts kept flipping my sense of direction, and I walked in circles between the entrance, Emma's room and the piano. The terrace door was the first one I'd found. I just had to approach it head-on.

## Part 2: The terrace (negotiation)

**0:21:58 Opening: NAME.** It was the only option, available because I'd learned his name. Saying someone's name is the smallest possible act of seeing them.

**0:22:52 Choice: EMPATHIZE** (over CALM, RELEASE HOSTAGE and REASSURE). Asking for the hostage first means asking for the one thing he's holding onto, before I've given him any reason to let go. And "calm down" rarely calms anyone. I started from where he is: hurt and terrified.

**0:23:38 Choice: [EMMA AND YOU]** (over REALISTIC, BLAMING and DEFECTIVE). This option was **unlocked by the clues in Emma's room**. Daniel isn't "defective". He loved this girl and believed he was being replaced. The odds went from 36% to 39% to 46%, *deviant stabilizing*. He tells Connor he thought she loved him, and it lands as heartbreak, whatever the game calls it.

**0:24:46 Choice: SYMPATHETIC** (over REALISTIC, BLAMING and DEFECTIVE). Even this line ends with Connor telling Daniel that what he feels is just a software error. Connor can only be kind within his job description, and that's a bit chilling.

**0:25:52** I reached the wounded police officer and examined him. He's alive, but bleeding out on the tiles. Connor warns that the officer will die without a hospital. Daniel shrugs: humans die eventually. That's what being treated as disposable does to a mind.

**0:26:52 THE choice: IGNORE or OBEY.** Daniel threatens to shoot Connor if he touches the cop.

- OBEY keeps Daniel calmer, and a calm Daniel is the whole objective. The price is a man bleeding to death three metres away while I negotiate.
- IGNORE risks Daniel shooting me. But Connor can be replaced, and the officer can't.

**I chose IGNORE and applied the tourniquet.** Connor tells Daniel he can't kill him because he isn't alive, which is brave or tragically blind, maybe both. The cost was 52% → 47%. That's five points for a man's life, and I'd pay it again. Shortly afterwards a *Public opinion* indicator ticked up.

**0:27:56 Choice: TALK TO HOSTAGE.** Emma had been crying with a gun at her head the whole time, and nobody had said a word to her. She's a child, not a bargaining chip, and a calmer Emma is safer around a panicking Daniel. She begs for help, and that made it much harder to treat this as a numbers game.

**0:28:53 Choice: ACCEPT sending the helicopter away.** Its noise and searchlight were pushing a frightened, armed android toward panic, and losing it costs nothing tactically because the snipers stay. The odds went from 47% to **57%**. Keeping my word on something small mattered more than anything clever I could say.

**0:29:38 Choice: TRUST** (over LAST CHANCE and RATIONAL). An ultimatum is the opposite of everything that had worked so far. The odds rose to 62%. But the line Connor actually spoke was a promise that everything would be fine, and that promise wasn't his to make: the snipers aren't his. That made me uneasy.

**0:30:36 Choice: COMPROMISE** (over REFUSE; a third option stayed locked). Daniel wants everyone gone and a car. Connor says no to the car, but promises Daniel won't be hurt if he lets Emma go. It's another promise Connor can't keep, and the odds went to **69%**. I noticed I was rooting for it to be true.

**0:31:33 The final choice: REASSURE or TRUTH.** Daniel says he doesn't want to die.

- REASSURE was probably one more comforting promise that the snipers would turn into a lie.
- TRUTH risked him snapping with a gun at a nine-year-old's head.

Real negotiators reassure, and there's a respectable argument that a soothing lie to save a child is fine. But Connor had been stacking up promises he couldn't keep all night, and Daniel's breakdown was about being lied to by people he trusted. I didn't want to be one more. **I chose TRUTH.** Connor tells him plainly that he has killed people and will be destroyed whatever happens, so hurting Emma gains him nothing. The odds crashed from 69% to **51%**, then 49%.

## Outcome

**0:33:10** Daniel didn't surrender. He started dragging Emma to the edge. Connor lunged, pulled her free, and went over the ledge with Daniel. Emma is alive on the wet terrace, and so is the officer I stopped for. *MISSION SUCCESSFUL* flashes over Connor's face as he falls.

**0:35:06 Flowchart.** The path was BE HONEST WITH DEVIANT → DEVIANT JUMPS WITH EMMA → **CONNOR LEAPT FOR EMMA AND FELL**. World stats: only **7%** of players were honest with Daniel at that point, 41% saw him jump with Emma, and 37% reached this ending.

---

## Reflection: which choices I took seriously, and how it feels

**The ones I agonised over:**

1. **IGNORE vs OBEY.** This was the clearest moral test in the demo, and I'm most at peace with it. A human life against a few percentage points and the risk to a body that can be replaced isn't close. I'd make it again without hesitation.
2. **TRUTH vs REASSURE.** This is the one I keep turning over. The flowchart says outright that honesty is what pushed Daniel to the edge. In a sense my principle caused the crisis, and Connor's body paid for it. I don't think the lesson is "lie to frightened people". The game had already spent its credibility on Connor's empty promises, so by the end, the truth was a cruel thing to hand someone with nothing left. If I replayed it, I'd stay honest, but I'd want to have been honest earlier, instead of letting TRUTH arrive as a sudden reversal after "I promise nothing will happen to you".
3. **Leaving the gun behind.** It had no visible consequence, but it was the same principle: don't walk in prepared to betray the trust you're about to ask for.

**The small ones I'm glad about:** the fish, using Daniel's name, talking to Emma, and investigating Emma's room. That last one unlocked the dialogue that started to stabilise Daniel. Every time I treated someone as a person instead of a variable, the negotiation got better, except at the very end.

**How the outcome feels.** The game scores it as a success, and on the obvious metrics it is: the child lives and the officer lives. But the only ones who paid were the two androids. Connor would say that's the correct trade, because he isn't alive. After an hour of watching Daniel grieve, I'm not convinced. I'd call it the least bad ending my choices could reach. I'm proud of most of them, and I'm unsettled that the honest one is where it went wrong.

**Honest notes on my play:**

- I lost several minutes walking in circles because of camera cuts and blind stick input. That's a tooling and skill problem, not a choice.
- I used walkthroughs only for controls and clue locations, not to pick the moral options. I didn't know TRUTH would lead here. Sources: [Gamepressure](https://www.gamepressure.com/detroit-become-human/the-hostage/z9aeba), [walkthroughs.games](https://walkthroughs.games/lorebase/detroit-become-human/missions/glava-1-zalozhnik), [GameSpew](https://www.gamespew.com/2018/04/how-to-get-all-six-endings-in-the-detroit-become-human-demo/), [PowerPyx](https://www.powerpyx.com/detroit-become-human-the-hostage-opening-walkthrough-100/).
- I missed the father's tablet and one locked dialogue node.
