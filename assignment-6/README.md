# Assignment 6: Style Guide Agent

F.A.M-E.D. (Fire Age Main-Eterra Dungeoneers) is my cooperative deck-building dungeon crawl. My capstone is its combat loop, built in Godot.

This agent holds my style rules, each with the GDD passage it comes from. It scores my game's content against them with a score and a reason, fixes what is under target, and scores again. No person acts during a run.

It has two loops:

| Loop | Content | Generator | Evaluator | Refiner |
|---|---|---|---|---|
| Narrative: `voice_loop.py` | Crew voice lines | AI model writes the lines | Code counts the fields. AI model judges invented lore. Score 1 to 5 and a reason | AI model rewrites each line from the reason |
| Aesthetic: `loop.py` | Screens of my Godot build | Loads the rules and checks each quote against its source | Code measures colour and layout. Score 1 to 5 and a reason | Code fixes copies of the screens |

## History

I used the aesthetic loop on my earlier builds as a plain code check. It had no AI model in it. For this assignment I added the AI loop (`voice_loop.py`), ran it, and the result is below.

## The assignment, line by line

| Assignment text | Answer | Proof |
|---|---|---|
| "Build an automated, self-correcting AI loop (Generator → Evaluator → Refiner) that rigorously enforces the specific aesthetic and narrative rules" | `voice_loop.py` (narrative, AI model) and `loop.py` (aesthetic) | Voice log line 32: `14 of 16 row(s) under target`. Line 63: `0 of 16`. Screen log line 107: `9 of 93 row(s) under target`. Line 225: `0 of 93` |
| "DO NOT invent a new universe." | `style_rules.json`: every rule has its source, section and quote. `sources/` holds the passages | Each run starts with one line for each rule: `GENERATE keep N-VOICE (REV: Crew voice lines) quote found` |
| "DO NOT use generic content." | The rules name the Board, the Ogre's intent, the Artifacts, the colour E8000D and the four seats: Captain, Pathfinder, Lorekeeper, Vaultwarden | Screen log line 156: `4 of 4 seat names found` |
| "DO NOT use binary pass/fail grading. The Evaluator must output a SCORE and a REASON." | Every row has a score from 1 to 5 and a reason. Target: 4 | `report.md` in each run folder |
| "DO NOT intervene in the loop." | One command for each loop. It asks nothing until it ends | The `REFINE` lines and the `STOP` line of each log |

Voice log: `runs/voice-run-2026-11-22/run.log`. Screen log: `runs/run-2026-11-22/run.log`.

## The rules

| Id | Kind | Rule, with the words of my source | Source |
|---|---|---|---|
| N-VOICE | Narrative | "Each line needs speaker, event trigger, source context, tone, length and content-review status." | GDD v8 review, Crew voice lines |
| N-NOINVENT | Narrative | "Avoid invented backstory, claims about unverified bosses and instructions that contradict the actual rules." | GDD v8 review, Crew voice lines |
| N-01 | Narrative | The four seats: "Captain, Pathfinder, Lorekeeper, Vaultwarden" | Design decisions, section 1 |
| A-01 | Aesthetic | Colours on the Board and Artifacts come from my palette: "Core Combat \| E8000D" | GDD v8 review, colour table |
| G-01, G-03 | Layout | No overlap, all on screen: "Readable cards, intent and motion" | GDD v8 review, row W3 |
| G-02 | Layout | "Scroll or expand the hand; never shrink text" | Design decisions, section 13 |
| G-04 | Layout | "3 log tabs at the right" | Design decisions, section 13 |
| G-05 | Layout | "Ogre intent and target always show outside the log" | Design decisions, section 13 |
| N-02 | Layout | "board in the center" | Design decisions, section 2 |

The score steps of each rule are in `style_rules.json`. Rules with no number or no settled fact in my sources (boss identity, effect text, dungeon story, spacing and 6 more) are listed there as open. The agent does not invent them.

## Run it

```
pip install -r requirements.txt
python voice_loop.py runs/my-voice-run
python loop.py input/rects.txt runs/my-run --png input/captures
python tests/test_faults.py input/rects.txt runs/fault-test
```

`voice_loop.py` needs the `claude` or the `codex` command line tool, signed in. `loop.py` needs only Python 3 with Pillow and numpy.

## Result 1: narrative loop (AI model)

The AI model wrote 8 crew voice lines from a short brief: 4 seats at 2 fight events. The brief does not hold the rules. The Evaluator holds them.

| Round | Rows under target | What happened |
|---|---|---|
| 1 | 14 of 16 | All 8 lines lacked 4 of the 6 fields. 6 lines had invented lore |
| 2 | 0 of 16 | The AI model rewrote the lines from the reasons. Every row has 5 |

| Line | Round 1 | REASON of the Evaluator | Round 2, after the Refiner |
|---|---|---|---|
| Pathfinder, fight starts | "Cracked floor, low ceiling, one ugly exit. I'll find us a better one." Score 2 | "'Cracked floor,' 'low ceiling,' and 'one ugly exit' invent environmental facts." | "Cards ready, crew. Let us find a way through together." Score 5 |
| Lorekeeper, Ogre shows its intent | "Ah. That explains the flattened helmets in the entry hall." Score 2 | "'flattened helmets' invents items and their condition, and 'the entry hall' invents a location." | "Ah. Its intent is above the board. Consider it carefully." Score 5 |
| Every line, rule N-VOICE | Speaker and trigger only. Score 1 | "2 of 6 fields correct: source context is missing; tone is missing; review status is missing; length says None, the text has 14 words" | All six fields. Score 5. "6 of 6 fields correct" |

One line after the loop, with the fields my GDD asks for:

```
speaker: Lorekeeper | trigger: Ogre shows its intent | tone: Dry, analytical | length: 10
source_context: Ogre intent appears above the board. | review_status: draft, not reviewed
text: Ah. Its intent is above the board. Consider it carefully.
```

The judge scores against `sources/voice_facts.txt`: passages of my GDD, and nothing else counts as verified. Every prompt and reply of the model is in `runs/voice-run-2026-11-22/round1/` and `round2/`.

## Result 2: aesthetic loop

Input: 3 menu screens and the fight screen of my Godot build, each at 3 window sizes.

| Round | Rows under target |
|---|---|
| 1 | 9 of 93 |
| 2 | 0 of 93 |

| Rule and screen | Round 1 | Round 2, on the copy |
|---|---|---|
| A-01, fight | Score 1. "0% of chromatic pixels inside the boss and artifact mask are in the palette" | Score 5. "100% ..." |
| N-01, This is your party | Score 1. "0 of 4 seat names found in element names: none" | Score 5. "4 of 4 seat names found ..." |

| My build, round 1 | The Refiner's copy, round 2 |
|---|---|
| ![fight screen of my build](input/captures/1280x720_fight.png) | ![copy with palette colours](runs/run-2026-11-22/round1_png_palette/1280x720_fight.png) |

The copy is a marker and not final art. On the Board and the Artifacts it sets each coloured pixel to the nearest colour of my palette. It shows where my build leaves the palette.

Of the 93 rows, 39 have a score and 54 say "not measured" with the reason (for example, a menu has no screenshot, so it gets no colour score).

Fault test: 5 planted layout faults, 5 caught, each with a score and a reason (`runs/fault-test/fault_test.txt`).

## Where I use it in my production

These runs used the aesthetic loop only, before the AI loop existed. They still had rule A-02 (see below), so their counts are higher than they are today.

| Date | Build | Rows | With a score | Under target | What I did with the reasons |
|---|---|---|---|---|---|
| 2026-11-20 | Godot v8D, start | 105 | 42 | 12 | 3 fix items: palette on the Board, colour outside it, seat names on the race menu |
| 2026-11-20 | Godot v8D, review | 165 | 71 | 34 | Review report, next to 16 findings by eye |
| 2026-11-21 | Godot v9A | 30 | 15 | 2 | Portrait layout findings in the art check |
| 2026-11-22 | Godot v8E | 195 | 88 | 41 | The build failed the style review. The rows are the open fix list |

## A rule I withdrew

Rule A-02 said: black and white outside the Board and the Artifacts. Its Refiner turned the rest of the screen grey. The result looked wrong, and the rule was wrong. My GDD says "The established tabletop direction is vintage black and white" about the tabletop game, and it gives role colours and loop colours for the screen. The tool had read more into the passage than it says. A-02 is now an open rule in `style_rules.json`, with no score and no fix. In my earlier builds this rule put the fight screen under target, and that was a false finding.

## Limits

| No. | Limit |
|---|---|
| 1 | The aesthetic loop is plain code with no model. The AI model is in the narrative loop |
| 2 | The aesthetic Refiner fixes copies and picks its fix by rule. The game build is not changed. The rows under target go to my coding agents as their fix list |
| 3 | The voice lines are drafts with the status "draft, not reviewed". They are not in the game yet |
| 4 | The AI judge can score the same line differently in two runs. Every prompt and reply is saved in the run folder |
| 5 | Score steps and colour tolerances are settings of the tool, not in my GDD. Each reason says so |
| 6 | `sources/` holds only the passages that the rules quote. My full GDD files are not in this public copy |
| 7 | Screenshots exist only for the fight screen. Menus get layout scores only |
| 8 | Tested on one PC: Windows 11, Python 3.12.3 |

## Files

| Path | Content |
|---|---|
| `voice_loop.py` | Narrative loop with the AI model |
| `loop.py`, `aesthetic.py`, `measure.py` | Aesthetic loop |
| `style_rules.json`, `sources/` | The style guide and the quoted passages |
| `input/` | Layouts and fight screenshots from my build |
| `runs/` | The logs, reports, prompts, replies and fixed copies |
| `tests/test_faults.py` | The fault test |
| `DELIVERY.md` | The short text for the class form |
