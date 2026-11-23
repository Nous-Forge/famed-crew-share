"""Plant 5 faults in copies of a rects file and check the loop flags each one with the expected rule.

Usage:   python tests/test_faults.py RECTS_FILE OUT_DIR
Example: python tests/test_faults.py input/rects.txt runs/fault-test   (run it from the assignment-6 folder)
Faults (all on screen '1280 x 720 | Choose your race' unless noted):
  F1 overlap:      Button moved onto the Label            -> expect G-01
  F2 text no fit:  Elf text box marked not fitting        -> expect G-02
  F3 outside:      Elf moved to x = -60                   -> expect G-03
  F4 stacked:      Man moved onto Dwarf                   -> expect G-01
  F5 intent/log:   new 'Chat log' and 'Ogre intent' overlap -> expect G-05
Exit code: 0 when 5 of 5 are caught, 1 when a fault is missed, 2 when an input file is missing.
"""
import copy
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ folder beside the code
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from measure import parse, measure  # noqa: E402
from loop import evaluate_screen, serialize, generate, InputError, utf8_console  # noqa: E402

EXPECT = {"F1": "G-01", "F2": "G-02", "F3": "G-03", "F4": "G-01", "F5": "G-05"}


def find(screen, name):
    return next(e for e in screen["elements"] if e["name"] == name)


def faults(screens):
    s = [x for x in screens if x["w"] == 1280 and "race" in x["title"]][0]
    out = {}

    f1 = copy.deepcopy(screens)
    s1 = f1[screens.index(s)]
    lab, btn = find(s1, "@Label@8"), find(s1, "@Button@89")
    btn["x"], btn["y"] = lab["x"], lab["y"]
    out["F1"] = f1

    f2 = copy.deepcopy(screens)
    find(f2[screens.index(s)], "Elf")["fits"] = False
    out["F2"] = f2

    f3 = copy.deepcopy(screens)
    find(f3[screens.index(s)], "Elf")["x"] = -60.0
    out["F3"] = f3

    f4 = copy.deepcopy(screens)
    d, m = find(f4[screens.index(s)], "Dwarf"), find(f4[screens.index(s)], "Man")
    m["x"], m["y"] = d["x"], d["y"]
    out["F4"] = f4

    f5 = copy.deepcopy(screens)
    s5 = f5[screens.index(s)]
    s5["elements"].append({"name": "Chat log", "x": 900.0, "y": 500.0, "w": 300.0, "h": 180.0, "inside": True, "fits": True})
    s5["elements"].append({"name": "Ogre intent", "x": 920.0, "y": 520.0, "w": 240.0, "h": 120.0, "inside": True, "fits": True})
    out["F5"] = f5
    return out


def main(rects_path, out_dir):
    if not os.path.isfile(rects_path):
        raise InputError(f"rects file not found: {rects_path}")
    with open(rects_path, encoding="utf-8", errors="replace") as f:
        screens = parse(f.read())
    if not [x for x in screens if x["w"] == 1280 and "race" in x["title"]]:
        raise InputError(f"{rects_path} has no screen '1280 x 720 | Choose your race': the planted faults need it")
    _, graded, dropped = generate(lambda m: None)
    graded = [r for r in graded if r.get("kind") != "voice"]  # the voice rules run in voice_loop.py
    os.makedirs(out_dir, exist_ok=True)
    caught = 0
    lines = []
    for key, fs in faults(screens).items():
        target = [x for x in fs if x["w"] == 1280 and "race" in x["title"]][0]
        rows = []
        for r in graded:
            res, _ = evaluate_screen(target, [r])
            rows.append(res[0])
        hit = [r for r in rows if r["rule"] == EXPECT[key] and r["pass"] is False]
        ok = bool(hit)
        caught += ok
        lines.append(f"{key} expect {EXPECT[key]}: {'CAUGHT' if ok else 'MISSED'} | " +
                     "; ".join(f"{r['rule']} {r['score']} {r['reason']}" for r in rows if r['pass'] is False))
        with open(os.path.join(out_dir, f"{key}.txt"), "w", encoding="utf-8") as f:
            f.write(serialize(fs))
    # clean run on the unmodified input: how many rows the rules put under target on the kept screens
    base_rows = []
    for s in screens:
        for r in graded:
            res, _ = evaluate_screen(s, [r])
            base_rows.append(res[0])
    base_fail = sum(1 for r in base_rows if r["pass"] is False)
    lines.append(f"CAUGHT {caught}/5")
    lines.append(f"BASELINE (unmodified input): {base_fail} of {len(base_rows)} rule-screen rows under target")
    with open(os.path.join(out_dir, "fault_test.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return caught


if __name__ == "__main__":
    utf8_console()
    if len(sys.argv) != 3:
        print("Usage: python tests/test_faults.py RECTS_FILE OUT_DIR", file=sys.stderr)
        sys.exit(2)
    try:
        n = main(sys.argv[1], sys.argv[2])
    except InputError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)
    sys.exit(0 if n == 5 else 1)
