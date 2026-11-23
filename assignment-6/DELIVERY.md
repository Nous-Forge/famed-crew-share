I built a style guide agent for my capstone: the combat loop of F.A.M-E.D. It holds my style rules, each with the passage of my GDD it comes from. It scores the screens of my Godot build against them with a score from 1 to 5 and a reason, fixes what it can on copies, and scores again. It runs from one command, with no person in the loop. In the demo run, 12 of 105 rows were under target in round 1 and 0 in round 2.

1. Style guide from my GDD: assignment-6/style_rules.json and assignment-6/sources/ (aesthetic, narrative and layout rules, each with its source and section).
2. Evaluator with SCORE and REASON: assignment-6/loop.py, aesthetic.py and measure.py. The report is assignment-6/runs/run-2026-11-22/report.md.
3. Automated loop with no human step: assignment-6/runs/run-2026-11-22/run.log (the round results are on lines 118 and 250).

Repository: https://github.com/Nous-Forge/famed-crew-share/tree/main/assignment-6
