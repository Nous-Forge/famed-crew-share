"""F.A.M-E.D. crew voice loop: Generator -> Evaluator -> Refiner, with an AI model, no human step.

Usage:   python voice_loop.py OUT_DIR [--rounds 5]
Example: python voice_loop.py runs/my-voice-run        (run it from this folder)

Generator: an AI model writes one crew voice line for each seat and fight event, from the brief only.
Evaluator: scores every line 1-5 with a REASON on the two narrative rules of style_rules.json.
           N-VOICE is counted by code. N-NOINVENT is judged by the AI model against my source facts.
Refiner:   the AI model gets each line under target with the REASON, and rewrites it.
The loop stops when every row has 4 or 5, or after the round cap.

It needs the `claude` or the `codex` command line tool, signed in. Every prompt and reply is saved.
Exit code: 0 when the loop ran. 2 when a file or the model is missing.
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from loop import generate, InputError, utf8_console  # noqa: E402

SEATS = ["Captain", "Pathfinder", "Lorekeeper", "Vaultwarden"]
EVENTS = ["the fight starts", "the Ogre shows its intent"]
FIELDS = ["speaker", "trigger", "source_context", "tone", "length", "review_status"]
WRITERS = [("claude", ["claude", "-p", "--output-format", "text"]),
           ("codex", ["codex", "exec", "--skip-git-repo-check", "-s", "read-only", "-"])]

BRIEF = """Game: F.A.M-E.D. (Fire Age Main-Eterra Dungeoneers), a cooperative deck-building dungeon crawl.
Scene: the combat loop. Four crew seats stand at the Board: Captain, Pathfinder, Lorekeeper, Vaultwarden.
The crew fights a boss. Its intent shows above the Board."""


def ask(prompt, dest, name, log):
    """Send PROMPT to the first model tool that answers. Save the prompt and the reply."""
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, name + ".prompt.txt"), "w", encoding="utf-8") as f:
        f.write(prompt)
    for tool, cmd in WRITERS:
        try:
            res = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", timeout=600, shell=(os.name == "nt"), cwd=dest)
        except (OSError, subprocess.TimeoutExpired) as e:
            log(f"MODEL {tool} failed: {type(e).__name__}")
            continue
        m = re.search(r"\[.*\]", res.stdout or "", re.S)
        if res.returncode == 0 and m:
            try:
                data = json.loads(m.group(0))
            except ValueError:
                log(f"MODEL {tool}: reply is not JSON")
                continue
            with open(os.path.join(dest, name + ".reply.json"), "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            log(f"MODEL {tool} answered {name}: {len(data)} item(s)")
            return data
        log(f"MODEL {tool}: exit {res.returncode}, no JSON list in the reply")
    raise InputError("no AI model answered. Install and sign in to the `claude` or the `codex` command line tool")


def words(text):
    return len(re.findall(r"[A-Za-z0-9']+", str(text)))


def generate_lines(dest, log):
    prompt = f"""{BRIEF}

Write one crew voice line for each of the 4 seats at each of these 2 events: {', '.join(EVENTS)}. That is 8 lines.
Make them vivid.
Reply with only a JSON list of 8 objects: {{"id": 1, "speaker": "...", "trigger": "...", "text": "..."}}"""
    return ask(prompt, dest, "generator", log)


def score_voice(line):
    """N-VOICE, by code: the six fields that my GDD asks for each line."""
    bad = []
    if line.get("speaker") not in SEATS:
        bad.append("speaker is not one of the four seats")
    for k in ("trigger", "source_context", "tone", "review_status"):
        if not str(line.get(k) or "").strip():
            bad.append(f"{k.replace('_', ' ')} is missing")
    n = words(line.get("text", ""))
    if line.get("length") != n:
        bad.append(f"length says {line.get('length')}, the text has {n} words")
    ok = len(FIELDS) - len(bad)
    score = 5 if ok == 6 else 3 if ok >= 4 else 1
    return score, f"{ok} of 6 fields correct" + (": " + "; ".join(bad) if bad else "")


def judge(lines, rule, facts, dest, log):
    """N-NOINVENT, by the AI model: SCORE and REASON for each line."""
    prompt = f"""You are the style guide Evaluator of the game F.A.M-E.D.
Rule N-NOINVENT, quoted from the Game Design Document: "{rule['source']['quote']}"

Source facts (the only facts that are verified):
{facts}

Score each voice line from 1 to 5 against the rule.
5 = uses only the source facts. 4 = one small unverified detail. 3 = one invented fact.
2 = two or more invented facts. 1 = names an unverified boss, or tells the player something against the rules.
Any place, person, past event, item or creature that is not in the source facts is an invented fact.
The REASON names the exact words that break the rule, or says that none do.

Lines:
{json.dumps([{"id": x["id"], "speaker": x.get("speaker"), "text": x.get("text")} for x in lines], ensure_ascii=False, indent=1)}

Reply with only a JSON list: {{"id": 1, "score": 1, "reason": "..."}}"""
    out = {int(x["id"]): x for x in ask(prompt, dest, "evaluator", log)}
    return {i: (max(1, min(5, int(v["score"]))), str(v["reason"])) for i, v in out.items()}


def refine_lines(lines, rows, rules, facts, dest, log):
    """Refiner: the AI model rewrites each line under target. Its input is the REASON of the Evaluator."""
    todo = {}
    for r in rows:
        if r["score"] < 4:
            todo.setdefault(r["id"], []).append(r)
    work = [{"line": x, "findings": [{"rule": r["rule"], "score": r["score"], "reason": r["reason"]} for r in todo[x["id"]]]}
            for x in lines if x["id"] in todo]
    prompt = f"""You are the Refiner of the style guide loop of the game F.A.M-E.D.
Rules, quoted from the Game Design Document:
N-VOICE: "{rules['N-VOICE']['source']['quote']}"
N-NOINVENT: "{rules['N-NOINVENT']['source']['quote']}"

Source facts (the only facts that are verified):
{facts}

Each item below is a voice line and the Evaluator's findings. Fix exactly what each REASON names. Keep the speaker and the trigger.
Every line needs all of: id, speaker, trigger, source_context (which source fact the line rests on), tone, length (the word count of text), review_status ("draft, not reviewed"), text.

{json.dumps(work, ensure_ascii=False, indent=1)}

Reply with only a JSON list of the rewritten lines."""
    new = {int(x["id"]): x for x in ask(prompt, dest, "refiner", log)}
    out = []
    for x in lines:
        y = new.get(x["id"])
        if y:
            y["id"] = x["id"]
            log(f"REFINE line {x['id']}: \"{x.get('text')}\" -> \"{y.get('text')}\"")
        out.append(y or x)
    return out, len(new)


def run(out_dir, rounds=5):
    all_rules, graded, _ = generate(lambda m: None)
    rules = {r["id"]: r for r in graded if r.get("kind") == "voice"}
    if set(rules) != {"N-VOICE", "N-NOINVENT"}:
        raise InputError("rules N-VOICE and N-NOINVENT did not pass the source check")
    with open(os.path.join(HERE, all_rules["voice_facts"]), encoding="utf-8") as f:
        facts = f.read().strip()
    os.makedirs(out_dir, exist_ok=True)
    logf = open(os.path.join(out_dir, "run.log"), "w", encoding="utf-8")

    def log(msg):
        print(msg)
        logf.write(msg + "\n")
        logf.flush()

    for r in rules.values():
        log(f"GENERATE keep {r['id']} ({r['source']['file']}: {r['source']['section']}) quote found")
    lines = generate_lines(os.path.join(out_dir, "round1"), log)
    for i, x in enumerate(lines, 1):
        x["id"] = i
        log(f"GENERATE line {i} | {x.get('speaker')} | {x.get('trigger')} | \"{x.get('text')}\"")
    history, rows = [], []
    for rnd in range(1, rounds + 1):
        dest = os.path.join(out_dir, f"round{rnd}")
        log(f"--- ROUND {rnd} ---")
        verdicts = judge(lines, rules["N-NOINVENT"], facts, dest, log)
        rows = []
        for x in lines:
            s, why = score_voice(x)
            rows.append({"id": x["id"], "rule": "N-VOICE", "score": s, "reason": why})
            s, why = verdicts.get(x["id"], (1, "the Evaluator gave no verdict for this line"))
            rows.append({"id": x["id"], "rule": "N-NOINVENT", "score": s, "reason": why})
        for r in rows:
            tag = "meets target" if r["score"] >= 4 else "below target"
            log(f"ROUND {rnd} EVAL line {r['id']} | {r['rule']} | score {r['score']} | {tag} | {r['reason']}")
        under = sum(1 for r in rows if r["score"] < 4)
        history.append({"round": rnd, "under_target": under})
        with open(os.path.join(dest, "lines.json"), "w", encoding="utf-8") as f:
            json.dump(lines, f, indent=2, ensure_ascii=False)
        log(f"ROUND {rnd} RESULT: {under} of {len(rows)} row(s) under target (score below 4)")
        if not under:
            log(f"ROUND {rnd} STOP: every row meets the target")
            break
        if rnd == rounds:
            log(f"ROUND {rnd} STOP: round cap; {under} row(s) stay under target")
            break
        lines, n = refine_lines(lines, rows, rules, facts, dest, log)
        log(f"ROUND {rnd} REFINE: the model rewrote {n} line(s) from the reasons")
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump({"history": history, "rows": rows, "lines": lines}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("| line | speaker | trigger | text | rule | score | reason |\n|---|---|---|---|---|---|---|\n")
        by = {x["id"]: x for x in lines}
        for r in rows:
            x = by[r["id"]]
            f.write(f"| {r['id']} | {x.get('speaker')} | {x.get('trigger')} | {x.get('text')} | {r['rule']} | {r['score']} | {r['reason']} |\n")
    logf.close()
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--rounds", type=int, default=5)
    a = ap.parse_args()
    utf8_console()
    try:
        rows = run(a.out, a.rounds)
    except InputError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)
    print(f"DONE: {len(rows)} rule-line rows, {sum(1 for r in rows if r['score'] < 4)} under target (score below 4)")
