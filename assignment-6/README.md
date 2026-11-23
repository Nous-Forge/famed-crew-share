# Assignment 6: Style Guide Agent

F.A.M-E.D. (Fire Age Main-Eterra Dungeoneers) is my cooperative deck-building dungeon crawl. My capstone is its combat loop, built in Godot.

This agent holds my style rules, each with the GDD passage it comes from. It scores my game's content against them with a score and a reason, fixes what is under target, and scores again. No person acts during a run.

It has two loops:

| Loop | Content | Generator | Evaluator | Refiner |
|---|---|---|---|---|
| Narrative: `voice_loop.py` | Crew voice lines | AI model writes the lines | Code counts the fields. AI model judges invented lore. Score 1 to 5 and a reason | AI model rewrites each line from the reason |
| Aesthetic: `loop.py` | Screen layouts of my Godot build | Loads the rules and checks each quote against its source | Code measures the layout and the seat names. Score 1 to 5 and a reason | Code fixes copies of the layouts |

## History

I used the aesthetic loop on my earlier builds as a plain code check. It had no AI model in it. For this assignment I added the AI loop (`voice_loop.py`), ran it, and the result is below.

## The assignment, line by line

| Assignment text | Answer | Proof |
|---|---|---|
| "Build an automated, self-correcting AI loop (Generator → Evaluator → Refiner) that rigorously enforces the specific aesthetic and narrative rules" | `voice_loop.py` (narrative, AI model) and `loop.py` (aesthetic) | Voice log line 32: `14 of 16 row(s) under target`. Line 63: `0 of 16`. Screen log line 85: `6 of 72 row(s) under target`. Line 175: `0 of 72` |
| "DO NOT invent a new universe." | `style_rules.json`: every rule has its source, section and quote. `sources/` holds the passages | Each run starts with one line for each rule: `GENERATE keep N-VOICE (REV: Crew voice lines) quote found` |
| "DO NOT use generic content." | The rules name the Board, the Ogre's intent, the log and the four seats: Captain, Pathfinder, Lorekeeper, Vaultwarden | Screen log line 124: `4 of 4 seat names found` |
| "DO NOT use binary pass/fail grading. The Evaluator must output a SCORE and a REASON." | Every row has a score from 1 to 5 and a reason. Target: 4 | `report.md` in each run folder |
| "DO NOT intervene in the loop." | One command for each loop. It asks nothing until it ends | The `REFINE` lines and the `STOP` line of each log |

Voice log: `runs/voice-run-2026-11-22/run.log`. Screen log: `runs/run-2026-11-22/run.log`.

## The rules

| Id | Kind | Rule, with the words of my source | Source |
|---|---|---|---|
| N-VOICE | Narrative | "Each line needs speaker, event trigger, source context, tone, length and content-review status." | GDD v8 review, Crew voice lines |
| N-NOINVENT | Narrative | "Avoid invented backstory, claims about unverified bosses and instructions that contradict the actual rules." | GDD v8 review, Crew voice lines |
| N-01 | Narrative | The four seats: "Captain, Pathfinder, Lorekeeper, Vaultwarden" | Design decisions, section 1 |
| G-01, G-03 | Aesthetic, layout | No overlap, all on screen: "Readable cards, intent and motion" | GDD v8 review, row W3 |
| G-02 | Aesthetic, layout | "Scroll or expand the hand; never shrink text" | Design decisions, section 13 |
| G-04 | Aesthetic, layout | "3 log tabs at the right" | Design decisions, section 13 |
| G-05 | Aesthetic, layout | "Ogre intent and target always show outside the log" | Design decisions, section 13 |
| N-02 | Aesthetic, layout | "board in the center" | Design decisions, section 2 |

The score steps of each rule are in `style_rules.json`. Rules with no number or no settled fact in my sources (boss identity, effect text, dungeon story, spacing and 6 more) are listed there as open. The agent does not invent them.

## Run it

```
pip install -r requirements.txt
python voice_loop.py runs/my-voice-run
python loop.py input/rects.txt runs/my-run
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

Input: the layouts of 3 menu screens of my Godot build, each at 3 window sizes. My build writes one box for each element of a screen.

| Round | Rows under target |
|---|---|
| 1 | 6 of 72 |
| 2 | 0 of 72 |

| Rule and screen | Round 1 | Round 2, on the copy |
|---|---|---|
| N-01, Choose your race | Score 1. "0 of 4 seat names found in element names: none" | Score 5. "4 of 4 seat names found in element names: Captain, Pathfinder, Lorekeeper, Vaultwarden" |

Of the 72 rows, 36 have a score. The other 36 say "not measured" with the reason, for example a menu with no log.

My build passes the layout rules, so I planted 5 layout faults in copies and ran the loop on each (`runs/fault-test/`):

| Fault, planted on Choose your race | Rule, score and REASON | Refiner |
|---|---|---|
| F1: the button on the title | G-01, 2. "1 overlapping pair(s): @Label@8 x @Button@89 (4704 px2)" | Fixed: "moved @Button@89 right 168px to clear @Label@8" |
| F2: a text that does not fit | G-02, 2. "1 element(s) do not fit their text box: Elf" | Not fixed. It says: "Elf text does not fit (geometry cannot fix)" |
| F3: Elf at x = -60 | G-03, 1. "1 element(s) outside the screen: Elf" | Fixed: "clamped Elf to (0,270)" |
| F4: Man on Dwarf | G-01, 2. "1 overlapping pair(s): Dwarf x Man (18240 px2)" | Fixed: "moved Man right 120px to clear Dwarf" |
| F5: Ogre intent on the log | G-05, 1. "boss intent x log overlap 28800 px2" | Not fixed after 5 rounds |

The Evaluator caught 5 of 5. The Refiner fixed 3 and reported the 2 it could not fix.

The fight screen of my build, for reference:

![fight screen of my build](input/captures/1280x720_fight.png)

## Where I use it in my production

These runs used the aesthetic loop only, before the AI loop existed. They still had the 2 colour rules that I withdrew (see below), so their counts are higher than they are today.

| Date | Build | Rows | With a score | Under target | What I did with the reasons |
|---|---|---|---|---|---|
| 2026-11-20 | Godot v8D, start | 105 | 42 | 12 | 3 fix items. Seat names on the race menu was right. The 2 colour items were false findings (see below) |
| 2026-11-20 | Godot v8D, review | 165 | 71 | 34 | Review report, next to 16 findings by eye |
| 2026-11-21 | Godot v9A | 30 | 15 | 2 | Portrait layout findings in the art check |
| 2026-11-22 | Godot v8E | 195 | 88 | 41 | The build failed the style review. The rows are the open fix list |

## An error I found: the 2 colour rules

The first version had 2 colour rules. A-01 said that every coloured pixel on the Board is a palette colour. A-02 said that the screen is black and white outside the Board. Their Refiner repainted copies of my fight screen: one copy with flat palette colours, one copy grey. Both copies looked wrong.

The cause: the tool has no picture of the look I want. It took both rules from text only, and it read more into the text than the text says.

| Rule | What my GDD says | What the tool made of it |
|---|---|---|
| A-01 | "Core Combat \| E8000D": a colour with a meaning, for the combat loop | Every coloured pixel of the art must be a palette colour |
| A-02 | "The established tabletop direction is vintage black and white": about the tabletop game | No colour on the screen outside the Board |

Both rules are now open in `style_rules.json`, with no score and no fix. In my earlier builds they put the fight screen under target, and those were false findings. A colour rule needs a reference picture that I approve. That is the next step.

## Limits

| No. | Limit |
|---|---|
| 1 | The aesthetic loop is plain code with no model. The AI model is in the narrative loop |
| 2 | The aesthetic Refiner fixes copies of the layout and picks its fix by rule. The game build is not changed. The rows under target go to my coding agents as their fix list |
| 3 | The voice lines are drafts with the status "draft, not reviewed". They are not in the game yet |
| 4 | The AI judge can score the same line differently in two runs. Every prompt and reply is saved in the run folder |
| 5 | The score steps are settings of the tool, not in my GDD |
| 6 | `sources/` holds only the passages that the rules quote. My full GDD files are not in this public copy |
| 7 | No colour rule is scored (see the error above). The layout input holds the 3 menus, not the fight screen |
| 8 | Tested on one PC: Windows 11, Python 3.12.3 |

## Files

| Path | Content |
|---|---|
| `voice_loop.py` | Narrative loop with the AI model |
| `loop.py`, `aesthetic.py`, `measure.py` | Aesthetic loop |
| `style_rules.json`, `sources/` | The style guide and the quoted passages |
| `input/` | Layouts of the menus, and fight screenshots, from my build |
| `runs/` | The logs, reports, prompts, replies and fixed copies |
| `tests/test_faults.py` | The fault test |
| `DELIVERY.md` | The short text for the class form |
