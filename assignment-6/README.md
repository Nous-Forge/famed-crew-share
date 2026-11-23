# Assignment 6: Style Guide Agent

F.A.M-E.D. (Fire Age Main-Eterra Dungeoneers) is my cooperative deck-building dungeon crawl for one to four players. My capstone for this course is its combat loop, built in Godot.

For this assignment I built a style guide agent for that game. It holds my style rules, each with the passage of my GDD it comes from. It scores the screens of my game build against those rules with a score and a reason, fixes what it can on copies, and scores again. No person acts between the start and the end of a run.

I run my project as a small studio of AI agents (the chart is in [Assignment 5](../assignment-5/README.md)). My Lead Designer agent wrote this tool on my order. I set the sources of its rules and their order of trust: my tabletop prototype first, then my GDD and my design decisions.

## The assignment, line by line

Line numbers point into `runs/run-2026-11-22/run.log`.

| Assignment text | Where this folder answers it | Proof in the run log |
|---|---|---|
| "Build an automated, self-correcting AI loop (Generator → Evaluator → Refiner) that rigorously enforces the specific aesthetic and narrative rules of your existing capstone game." | `loop.py`: `generate`, `evaluate`, `refine` and `copy_fixes`, in rounds. The aesthetic and narrative rules are in the table below. The loop itself is plain code with no model call (see Limits). | Line 118: `ROUND 1 RESULT: 12 of 105 row(s) under target`. Line 247: `ROUND 2 RESULT: 3 of 105 row(s) under target`. |
| "DO NOT invent a new universe. The style guide must be pulled directly from your existing Game Design Document (GDD) or prior assignments." | `style_rules.json`: every graded rule has a source, a section and the quoted passage. `sources/` holds the quoted passages. The sources are my GDD v8 review text and my design decisions from Assignment 4, and my Tabletop Simulator prototype. | Lines 3 to 12, one for each rule. Example: `GENERATE keep G-01 (REV: Pixel and text table, row W3) quote found`. |
| "DO NOT use generic content. If a stranger can't tell exactly what game the rules are for, you will get a 0 for Specificity." | The rules name the Board, the Ogre's intent, the Artifacts, the Core Combat colour E8000D and the four seats: Captain, Pathfinder, Lorekeeper, Vaultwarden. The screens are my game's own: Choose your race, Choose your class, This is your party, and the fight. | Line 169: `This is your party \| N-01 \| score 5 \| meets target \| 4 of 4 seat names found in element names: Captain, Pathfinder, Lorekeeper, Vaultwarden`. |
| "DO NOT use binary pass/fail grading. The Evaluator must output a SCORE and a REASON." | `loop.py`, `evaluate_screen` and `evaluate_extra`: each row gets a score from 1 to 5 and a reason. `runs/run-2026-11-22/report.md` shows both for all 105 rows. Its "meets target" column is only the score held against the target of 4. | Line 104: `A-02 \| score 1 \| below target \| 25.6% of pixels outside the boss and artifact mask are chromatic`. |
| "DO NOT intervene in the loop. The agent must identify violations and fix them independently." | One command starts the run. It asks nothing and reads no input until it ends. The Refiner fixes on copies, and the Evaluator scores the copies again. | Lines 122 to 130: the `REFINE COPY` lines. Line 248: `ROUND 2 STOP: the Refiner has no change left to make; 3 row(s) stay under target`. |

## What the agent enforces

The rule file is `style_rules.json`. It has 10 graded rules. The words in quotes are the passages of my sources.

| Id | Kind | Rule | Source and section | Score |
|---|---|---|---|---|
| A-01 | Aesthetic | Colours come from my palette. "Core Combat \| E8000D" is one row of it. | GDD v8 review, semantic colour family table | Inside the Board and Artifacts mask, share of coloured pixels close to a palette colour. 90% or more: 5. 50% or more: 3. Else 1. |
| A-02 | Aesthetic | Black and white base, with colour only on boss and artifact cards. "vintage black and white" | GDD v8 review, Look, first paragraph | Outside the mask, share of coloured pixels. Under 5%: 5. Under 20%: 3. Else 1. |
| N-01 | Narrative | The four seats of the crew. "Captain, Pathfinder, Lorekeeper, Vaultwarden" | Design decisions, section 1, roles | 4 seat names on the screen: 5. 1 to 3: 3. None: 1. |
| N-03 | Name (source check) | The board is the "Board Cabinet" in my tabletop prototype. | Tabletop Simulator save 22, object list | Checked by the Generator. Not scored. |
| G-01 | Layout | No overlap. "Readable cards, intent and motion" | GDD v8 review, pixel and text table, row W3 | 0 overlapping pairs: 5. 1 or 2: 2. 3 or more: 1. |
| G-02 | Layout | Text fits its box. "Scroll or expand the hand; never shrink text" | Design decisions, section 13, Board and log | All fit: 5. Else 2. |
| G-03 | Layout | Every element stays on the screen. Same passage as G-01. | GDD v8 review, pixel and text table, row W3 | All inside: 5. Else 1. |
| G-04 | Layout | The log sits at the right. "3 log tabs at the right" | Design decisions, section 13, Board and log | Right half and inside: 5. Right half only: 2. Else 1. |
| G-05 | Layout | The boss intent stays outside the log. "Ogre intent and target always show outside the log" | Design decisions, section 13, Board and log | No overlap: 5. Any overlap: 1. |
| N-02 | Layout | "board in the center" | Design decisions, section 2, Look and feel | Board centre within 10% of the screen width: 5. Else 1. |

Narrative rules that wait. They are in the rule file as open, and they are not scored:

| Id | Rule | Why it is not scored yet |
|---|---|---|
| N-VOICE | Each crew voice line has a speaker, trigger, source context, tone, length and review status. | It needs the log text. The layout input holds no voice lines. |
| N-NOINVENT | No invented backstory, no claims about unverified bosses, no instruction against the actual rules. | It needs a judge that reads text and the rulebook. |
| N-BOSS | Boss identity. | My sources disagree: Ogre (GDD v8 review, provisional), Bauglor (GDD Rev5), Troll (prototype of weeks 4 and 5). Not scored until I settle it. |
| N-EFFECT | Artifact and consumable effect text. | Not in my sources yet. |
| N-DUNGEON | Dungeon story. | Not in my sources yet. |

Seven more layout and colour rules are open because my sources give no number for them: spacing, clutter, balance, minimum text size, contrast, word count and colour tolerance. The agent does not invent the number. It lists the rule as open.

## How the loop works

| Stage | What it is in this code |
|---|---|
| Content under test | The loop does not generate the content. The content is what my game build produces: the layout of each screen (`input/rects.txt`, one box for each element) and screenshots of the fight (`input/captures/`). My coding agents wrote that game. |
| Generator (`generate`) | The rule builder. It loads `style_rules.json` and checks every rule's quote against its source file. A quote that is not found drops the rule and lists it. A missing file stops the run with an error. |
| Evaluator (`evaluate`) | One row for each rule on each screen. Each row has a score from 1 to 5 and a reason. A rule that cannot be measured on a screen gets no score, and the reason says why. It never guesses. |
| Refiner (`refine`, `copy_fixes`) | It takes the rows under target and fixes on copies. It moves overlapping or off-screen elements in a copy of the layout. In copies of the screenshots it sets colours inside the mask to the nearest palette colour and turns colour outside the mask grey. It adds the four seat names as labels to a copy of the party screen. |
| Rounds | The Evaluator scores the copies again. The run stops when every measured row has 4 or 5, when the Refiner has no change left to make, or after 5 rounds. No person acts in between. |

```
pip install -r requirements.txt
python loop.py input/rects.txt runs/my-run --png input/captures
```

It needs Python 3 with Pillow and numpy. I tested it with Python 3.12.3 on Windows 11. It needs no account, no API key and no network. The demo run took 33 seconds on my PC.

## The demo run

Input: the layout of 3 menu screens at 3 window sizes (9 layouts, from the menu work for Godot v8D) and the fight screenshot at 3 sizes (the start point of Godot v8D). Both are from 2026-11-20. Output: `runs/run-2026-11-22/`, with the console in `runs/run-2026-11-22.console.txt`.

| Number | Value |
|---|---|
| Rows (one rule on one screen) | 105 |
| Rows under target in round 1 | 12 |
| Rows under target in round 2 | 3 |
| Rounds | 2. Then the Refiner had no change left. |
| Final rows with a score of 4 or 5 | 39 |
| Final rows with no score ("not measured", with the reason) | 63 |

Three rows, before and after the Refiner:

| Rule and screen | Round 1 | Round 2, on the copy |
|---|---|---|
| A-01, fight 1280x720 | Score 1. "0% of chromatic pixels inside the boss and artifact mask are in the palette" | Score 5. "100% of chromatic pixels inside the boss and artifact mask are in the palette" |
| A-02, fight 1280x720 | Score 1. "25.6% of pixels outside the boss and artifact mask are chromatic" | Score 5. "0.0% of pixels outside the boss and artifact mask are chromatic" |
| N-01, This is your party 1280x720 | Score 1. "0 of 4 seat names found in element names: none" | Score 5. "4 of 4 seat names found in element names: Captain, Pathfinder, Lorekeeper, Vaultwarden" |

The 3 rows that stay under target are N-01 on Choose your race at the 3 sizes. The Refiner adds seat labels only to the party screen, so it has no fix for them and the loop stops.

The round 1 scores are the findings about my game. On the Board and the Artifacts, no coloured pixel is within the tolerance of my palette. Outside them, 20% to 26% of the pixels carry colour, and my GDD asks for a black and white base.

Pictures: `runs/run-2026-11-22/round1_maskbox_1280x720_fight.png` shows the mask in red. `round1_png_palette/` and `round1_png_desat/` hold the fixed copies.

## The fault test

`python tests/test_faults.py input/rects.txt runs/fault-test` plants 5 faults in copies of the layout and checks that the right rule scores each one under target. Result: 5 of 5 caught (`runs/fault-test/fault_test.txt`). The test covers the five layout rules G-01 to G-05. On the unchanged layout these rules put 0 of 90 rows under target.

| Fault | Planted on Choose your race, 1280x720 | Rule | Score and reason |
|---|---|---|---|
| F1 | The button moved onto the title label | G-01 | 2. "1 overlapping pair(s): @Label@8 x @Button@89 (4704 px2)" |
| F2 | Elf marked as text that does not fit | G-02 | 2. "1 element(s) do not fit their text box: Elf" |
| F3 | Elf moved to x = -60 | G-03 | 1. "1 element(s) outside the screen: Elf" |
| F4 | Man moved onto Dwarf | G-01 | 2. "1 overlapping pair(s): Dwarf x Man (18240 px2)" |
| F5 | A chat log and an Ogre intent box that overlap | G-05 | 1. "boss intent x log overlap 28800 px2" |

## Where I use it in my production

I use this agent as the style check of my game builds since 2026-11-20. My review agents run it next to a check by eye. "With a score" leaves out the rows that are not measured.

| Date | Game version | Input | Rows | With a score | Under target | What happened to the reasons |
|---|---|---|---|---|---|---|
| 2026-11-20 | Godot v8D, start point and menu work | 3 menus at 3 sizes, fight at 3 sizes | 105 | 42 | 12, then 3 after the fixes on copies | They became 3 fix items for the game: palette on the Board, colour outside the Board and Artifacts, seat names on the race menu. |
| 2026-11-20 | Godot v8D, before review | 5 screens at 3 sizes | 165 | 71 | 34 | They went into the review report with 16 findings by eye, one line each. |
| 2026-11-20 | Godot v8D, after review | 5 screens at 3 sizes | 165 | 71 | 34 | The second review listed 16 findings. 6 items of the first review were fixed by then. |
| 2026-11-21 | Godot v9A | 3 fight regions at 3 sizes | 30 | 15 | 2 | Both are in the portrait size (the board overlaps the chat log, and the log is not at the right). They are in the art check report as portrait layout findings. |
| 2026-11-21 | Godot v9A | Fight screenshot at 3 sizes, the 2 colour rules | 6 | 6 | 6 | Recorded as style findings. That task changed no game code. |
| 2026-11-22 | Godot v8E | 6 screens at 3 sizes | 195 | 88 | 41 | The review failed the build on style, with 26 findings by eye. The rows are the open fix list. No fix is built yet. |

The runs on my PC used the full source files and the tool as it was on that day. The copy in this folder has the changes listed below.

## Limits

| No. | Limit |
|---|---|
| 1 | The loop is plain code. It calls no AI model. The same input gives the same output. The AI work is around it: agents wrote the game it checks, the rule file and the tool. |
| 2 | The fixes are on copies. The game build is not changed. A fixed copy shows what the rule asks for. The real fix is a task for my coding agents. |
| 3 | The Refiner picks its fix by the rule id of a row under target. It does not read the reason sentence. |
| 4 | Screenshots exist only for the fight screen. The menus are checked by layout only, so they get no colour score. The title, the combat log and the character sheet are not in this input. |
| 5 | The mask is the whole Board plus the Artifacts box, because the boss is drawn on the Board and my layout dump has no separate boss box. A-02 can miss colour on board tiles. |
| 6 | Four sets of numbers are not in my GDD: the colour tolerance of 24, the palette bands of 90% and 50%, the colour bands of 5% and 20%, and the centre band of 10%. My Lead Designer agent chose them. The tool says so in each reason ("set by Lead Designer, not in source"). The steps of each score, for example "1 or 2 overlapping pairs gives 2", are the tool's design too. My GDD gives the rule, not the scale. |
| 7 | In this folder the Generator checks the quotes against excerpts. `sources/` holds only the passages that the rules quote. On my PC it checks them against the full files. My full GDD files and the designer's spoken direction are not in this public copy. |
| 8 | N-01 reads element names. `input/rects.txt` holds names, not the visible text, so a seat name that is only in a label's text is not seen. |
| 9 | G-02 reads a fit flag that the game's layout dump writes. The tool does not measure text. Moving boxes cannot fix a text that does not fit, so the Refiner lists it as unfixed. |
| 10 | G-04 and G-05 need an element named log, and G-05 one named intent or ogre. The screens in this input have none, so both rules show "not measured" in the demo. The fault test covers G-05. |
| 11 | If the Refiner keeps moving elements without gain, the loop runs to the cap of 5 rounds. |
| 12 | Tested on one PC: Windows 11, Python 3.12.3. |

## What was changed by hand

My agents made these changes on my order. The loop did not make them.

| No. | Problem | Change |
|---|---|---|
| 1 | The first loop stopped after round 1 and left the rows under target to a person. | The Refiner fixes colour and seat names itself, on copies, and the loop scores again. |
| 2 | The colour rules measured the whole screenshot, and boss and artifact cards may carry colour. | A mask from the Board and Artifacts boxes: the palette rule inside, the black and white rule outside. |
| 3 | N-03 scored a name in my prototype save, not the game output. | It is a source check in the Generator, with no score. |
| 4 | Elements of zero size counted as visible seat names. | They are skipped. |
| 5 | The source paths were fixed paths on my PC. With a file missing, every rule was dropped and the report was empty. | Paths are relative to this folder. A missing source or input file is an error that names the file, with exit code 2. |
| 6 | The run crashed on Windows when an element name held an arrow sign. | The output is UTF-8. |
| 7 | "Logo" counted as the log, because the name search matched a part of a word. | The search matches whole words. |
| 8 | G-05 checked a character sheet against the log. The rule file says boss intent against the log. | The code follows the rule file. Planted fault F5 now uses an Ogre intent box. |
| 9 | At 1920x1080 the mask boxes were not scaled to the screenshot. | They are scaled to the screenshot size. |
| 10 | The summary lines said FAIL. | They say "under target". Each row had a score and a reason from the start. |

## Files

| Path | Content |
|---|---|
| `loop.py` | The loop: Generator, Evaluator, Refiner, report |
| `aesthetic.py` | Colour measures, the mask and the copy fixes for screenshots |
| `measure.py` | Layout parser and layout measures |
| `style_rules.json` | The style guide: 10 graded rules and 12 open rules, each with its source |
| `sources/` | Excerpts of my 3 sources: only the passages that the rules quote |
| `input/rects.txt` | Layout of 3 menu screens at 3 sizes, as my game build writes it |
| `input/captures/` | Fight screenshots at 3 sizes, each with its layout file |
| `tests/test_faults.py` | The fault test |
| `runs/run-2026-11-22/` | The demo run: `run.log`, `report.md`, `results.json`, the refined layout and the fixed copies |
| `runs/run-2026-11-22.console.txt` | The console of the demo run |
| `runs/fault-test/` | The fault test result and the 5 planted layouts |
| `requirements.txt` | Pillow and numpy, with the versions I used |
| `DELIVERY.md` | The short text for the class form |
