I built a style guide agent for my capstone: the combat loop of F.A.M-E.D. It holds my aesthetic and narrative rules, each with the passage of my GDD it comes from. An AI model writes crew voice lines. The Evaluator gives each line a score from 1 to 5 and a reason. The AI model rewrites the lines from the reasons, and the Evaluator scores again. A second loop does the same for the screens of my Godot build. Each loop runs from one command, with no person in the loop.

1. Style guide from my GDD: assignment-6/style_rules.json and assignment-6/sources/ (aesthetic, narrative and layout rules, each with its source and section).
2. Evaluator with SCORE and REASON: assignment-6/voice_loop.py (narrative, AI model) and assignment-6/loop.py (aesthetic). Reports: assignment-6/runs/voice-run-2026-11-22/report.md and assignment-6/runs/run-2026-11-22/report.md.
3. Automated loop with no human step: assignment-6/runs/voice-run-2026-11-22/run.log and assignment-6/runs/run-2026-11-22/run.log.

Repository: https://github.com/Nous-Forge/famed-crew-share/tree/main/assignment-6
