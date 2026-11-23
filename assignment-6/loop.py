"""F.A.M-E.D. style guide loop: Generator -> Evaluator -> Refiner, no human step.

Usage:   python loop.py RECTS_FILE OUT_DIR [--rounds 5] [--png CAPTURE_DIR]
Example: python loop.py input/rects.txt runs/my-run --png input/captures   (run it from this folder)

Generator: loads style_rules.json and checks every rule's source quote against its file.
           A rule whose quote does not match is dropped and listed.
Evaluator: scores each graded rule 1-5 with a REASON on every screen and size in RECTS_FILE.
           A rule with no measure gives score null and a REASON; it is never guessed.
Refiner:   moves overlapping or outside elements on a COPY of the layout, then the loop runs again.
           It never edits the input file. Faults it cannot fix by moving are listed as unfixed.
           With --png it also writes fixed COPIES of the captures (palette inside the mask, grey outside it).

Paths in style_rules.json are relative to this folder.
Exit code: 0 when the loop ran. 2 when a rule, source or input file is missing or empty; the message names it.
"""
import argparse
import copy
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ folder beside the code
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import parse, measure, overlap_area  # noqa: E402
import aesthetic as ae  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "style_rules.json")


class InputError(Exception):
    """A rule, source or input file is missing or empty. The run stops with exit code 2."""


def utf8_console():
    """Element names can hold signs that a Windows console code page cannot print (for example U+2194)."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def resolve(path):
    """Source paths in style_rules.json are relative to this folder."""
    return path if os.path.isabs(path) else os.path.join(HERE, path)


def norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'").replace("“", '"').replace("”", '"')).strip()


def generate(log):
    """Generator: load rules, verify each quote against its source file.
    A missing rule file or source file stops the run (InputError). A quote that is not in its file drops the rule."""
    if not os.path.isfile(RULES_PATH):
        raise InputError("rule file not found: style_rules.json (it must sit beside loop.py)")
    with open(RULES_PATH, encoding="utf-8") as f:
        rules = json.load(f)
    text_cache, kept, dropped = {}, [], []
    for r in rules["graded"]:
        src = r["source"]["file"]
        spec = rules["sources"].get(src)
        ok, why = False, ""
        if not spec:
            why = "unknown source key"
        elif not os.path.isfile(resolve(spec["path"])):
            raise InputError(f"source file not found: {spec['path']} (source {src}, needed by rule {r['id']})")
        elif spec["type"] != "text":
            ok, why = True, "pdf: file present, quote not text-checked here"
        else:
            if src not in text_cache:
                with open(resolve(spec["path"]), encoding="utf-8", errors="replace") as f:
                    text_cache[src] = norm(f.read())
            if norm(r["source"]["quote"]) in text_cache[src]:
                ok, why = True, "quote found"
            else:
                why = "quote not found in file"
        entry = {"id": r["id"], "source": f"{src}: {r['source']['section']}", "check": why}
        if ok and (r.get("score") is not None or r.get("status")):
            kept.append(r)
            log(f"GENERATE keep {r['id']} ({entry['source']}) {why}")
        else:
            dropped.append(entry)
            log(f"GENERATE drop {r['id']} ({entry['source']}) {why}")
    if not kept:
        raise InputError("no rule left after the source check: " + "; ".join(f"{d['id']} {d['check']}" for d in dropped))
    return rules, kept, dropped


_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")


def _find(screen, word):
    """Elements whose name holds WORD as a whole word. 'Chat log', 'Log#77' and 'LogPanel' match 'log'; 'Logo' does not."""
    return [e for e in screen["elements"] if word in [w.lower() for w in _WORD.findall(e["name"])]]


def evaluate_screen(screen, rules):
    m = measure(screen)
    out = []
    for r in rules:
        rid = r["id"]
        if rid == "G-01":
            n = len(m["overlap_pairs"])
            score = 5 if n == 0 else (2 if n <= 2 else 1)
            reason = f"{n} overlapping pair(s)" + ("" if n == 0 else ": " + "; ".join(
                f"{p['a']} x {p['b']} ({p['px2']:.0f} px2)" for p in m["overlap_pairs"][:4]))
        elif rid == "G-02":
            n = len(m["not_fitting"])
            score = 5 if n == 0 else 2
            reason = f"{n} element(s) do not fit their text box" + ("" if n == 0 else ": " + ", ".join(m["not_fitting"][:6]))
        elif rid == "G-03":
            n = len(m["not_inside"])
            score = 5 if n == 0 else 1
            reason = f"{n} element(s) outside the screen" + ("" if n == 0 else ": " + ", ".join(m["not_inside"][:6]))
        elif rid == "G-04":
            logs = _find(screen, "log")
            if not logs:
                score, reason = None, "not measured: no element named 'log' on this screen"
            else:
                lg = logs[0]
                right = lg["x"] + lg["w"] / 2 >= screen["w"] / 2
                inside = lg["inside"]
                score = 5 if right and inside else (2 if right else 1)
                reason = f"{lg['name']} centre in right half: {right}; inside: {inside}"
        elif rid == "G-05":
            boss, lg = _find(screen, "intent"), _find(screen, "log")
            boss += [e for e in _find(screen, "ogre") if e not in boss]
            if not boss or not lg:
                score, reason = None, "not measured: needs an element named 'intent' or 'ogre' and one named 'log'"
            else:
                a = sum(overlap_area(s, l) for s in boss for l in lg)
                score = 5 if a == 0 else 1
                reason = f"boss intent x log overlap {a:.0f} px2"
        else:
            score, reason = None, f"{r.get('status', 'not measured')}: {r['measure']}"
        out.append({"rule": rid, "score": score, "reason": reason,
                    "pass": (score is not None and score >= 4) if score is not None else None})
    return out, m


def rects_for(png_path):
    """Rects for a FIGHT capture only: WxH_fight.png -> WxH_rects.json (same size and screen). Other PNGs: None."""
    base = os.path.basename(png_path)
    if not base.endswith("_fight.png"):
        return None
    return os.path.join(os.path.dirname(png_path), base.split("_")[0] + "_rects.json")


EXTRA = {"A-01", "A-02", "N-01", "N-02", "N-03"}


def evaluate_extra(screen, rules, png_path, tts_path):
    """Rules that need a PNG capture, text names or the TTS save. Scores only with the input present."""
    out = []
    stats = ae.png_stats(png_path) if png_path else None
    for r in rules:
        rid = r["id"]
        if rid == "A-01":
            rj = rects_for(png_path) if png_path else None
            if png_path and rj and os.path.exists(rj):
                ms = ae.masked_stats(png_path, rj)
                p_in = ms["inside_palette"]
                if p_in is None:
                    score, reason = None, "NEEDS PNG: no boss or artifact pixels in the mask"
                else:
                    score = 5 if p_in >= 0.9 else (3 if p_in >= 0.5 else 1)
                    reason = f"{p_in:.0%} of chromatic pixels inside the boss and artifact mask are in the palette (band: tool setting, not in my GDD)"
            elif stats is None or stats["palette_share"] is None:
                score, reason = None, "NEEDS PNG: no PNG capture or no chromatic pixels at this size"
            else:
                p = stats["palette_share"]
                score = 5 if p >= 0.9 else (3 if p >= 0.5 else 1)
                reason = f"{p:.0%} of chromatic pixels within {ae.FLAGGED_COLOUR_TOLERANCE} (tool setting, not in my GDD) of a palette colour"
        elif rid == "A-02":
            rj = rects_for(png_path) if png_path else None
            if png_path and rj and os.path.exists(rj):
                ms = ae.masked_stats(png_path, rj)
                c = ms["outside_chroma"]
                lo, hi = ae.FLAGGED_CHROMA_BANDS
                score = 5 if c < lo else (3 if c < hi else 1)
                reason = f"{c:.1%} of pixels outside the boss and artifact mask are chromatic (bands {lo:.0%}/{hi:.0%}: tool setting, not in my GDD)"
            else:
                score, reason = None, "not measured: boss mask missing (no TAG_rects.json next to the PNG)"
        elif rid == "N-01":
            seats = ae.role_names_on(screen)
            if not any(e["name"] for e in screen["elements"]):
                score, reason = None, "NEEDS TEXT: no element names"
            else:
                score = 5 if len(seats) == 4 else (3 if seats else 1)
                reason = f"{len(seats)} of 4 seat names found in element names: {', '.join(seats) or 'none'}"
        elif rid == "N-02":
            boards = [e for e in screen["elements"] if "board" in e["name"].lower()]
            if not boards:
                score, reason = None, "not measured: no element named 'board'"
            else:
                b = boards[0]
                cx = b["x"] + b["w"] / 2
                off = abs(cx - screen["w"] / 2) / screen["w"]
                score = 5 if off <= 0.10 else 1
                reason = f"{b['name']} centre offset {off:.1%} of width (band 10%: tool setting, not in my GDD)"
        elif rid == "N-03":
            score, reason = None, "GENERATOR CHECK: name checked in the source, not scored on game output"
        elif rid == "N-03-unused":
            ok = ae.tts_has(tts_path, "Board Cabinet")
            if ok is None:
                score, reason = None, "NEEDS TTS: save file not found"
            else:
                score = 5 if ok else 1
                reason = "'Board Cabinet' present in TTS save" if ok else "'Board Cabinet' absent from TTS save"
        else:
            score, reason = None, "not measured"
        out.append({"rule": rid, "score": score, "reason": reason,
                    "pass": (score >= 4) if score is not None else None})
    return out


def evaluate(screens, rules, log, rnd, png_dir=None, tts_path=None, desat_dir=None, orig_dir=None):
    rows = []
    rules = [r for r in rules if r.get("kind") != "voice"]  # the two voice rules run in voice_loop.py
    core = [r for r in rules if r["id"] not in EXTRA]
    extra = [r for r in rules if r["id"] in EXTRA]
    caps = ae.capture_screens(png_dir) if png_dir else []
    rows_src = []
    for s in screens:
        res, _ = evaluate_screen(s, core)
        res = res + evaluate_extra(s, extra, None, tts_path)
        rows_src.append((s, res))
    for c in caps:
        base = os.path.basename(c["path"])
        if desat_dir and os.path.exists(os.path.join(desat_dir, base)):
            a2 = os.path.join(desat_dir, base)
        elif orig_dir:
            a2 = os.path.join(orig_dir, base)
        else:
            a2 = c["path"]
        a1 = [r for r in extra if r["id"] == "A-01"]
        a2r = [r for r in extra if r["id"] != "A-01"]
        rows_src.append((c, evaluate_extra(c, a1, c["path"], tts_path) + evaluate_extra(c, a2r, a2, tts_path)))
    for s, res in rows_src:
        for x in res:
            rows.append({"size": f"{s['w']}x{s['h']}", "title": s["title"], **x})
            tag = "meets target" if x["pass"] else ("below target" if x["pass"] is False else "not measured")
            log(f"ROUND {rnd} EVAL {s['w']}x{s['h']} {s['title']} | {x['rule']} | score {x['score']} | {tag} | {x['reason']}")
    return rows


def refine(screens, log, rnd):
    """Refiner: move overlapping elements right or down, and clamp outside elements. Works on a copy."""
    fixed = copy.deepcopy(screens)
    actions = []
    for s in fixed:
        W, H = s["w"], s["h"]
        for _ in range(20):
            moved = False
            els = s["elements"]
            for i in range(len(els)):
                for j in range(i + 1, len(els)):
                    a, b = els[i], els[j]
                    if overlap_area(a, b) > 0:
                        ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
                        iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
                        if b["x"] + b["w"] + ix <= W:
                            b["x"] += ix
                            how = f"moved {b['name']} right {ix:.0f}px"
                        else:
                            b["y"] += iy
                            how = f"moved {b['name']} down {iy:.0f}px"
                        actions.append(f"{s['w']}x{s['h']} {s['title']}: {how} to clear {a['name']}")
                        moved = True
            if not moved:
                break
        for e in s["elements"]:
            if not e["inside"] or e["x"] < 0 or e["y"] < 0 or e["x"] + e["w"] > W or e["y"] + e["h"] > H:
                nx = min(max(e["x"], 0), max(0, W - e["w"]))
                ny = min(max(e["y"], 0), max(0, H - e["h"]))
                if (nx, ny) != (e["x"], e["y"]):
                    actions.append(f"{s['w']}x{s['h']} {s['title']}: clamped {e['name']} to ({nx:.0f},{ny:.0f})")
                    e["x"], e["y"] = nx, ny
                e["inside"] = True
    for a in actions:
        log(f"ROUND {rnd} REFINE {a}")
    unfixed = [f"{s['w']}x{s['h']} {s['title']}: {e['name']} text does not fit (geometry cannot fix)"
               for s in fixed for e in s["elements"] if not e["fits"]]
    for u in unfixed:
        log(f"ROUND {rnd} REFINE unfixed {u}")
    return fixed, actions, unfixed


def place_free(screen, w, h, taken):
    """First free rect of size w x h inside the screen (grid step 8 px) that overlaps no element or taken rect."""
    from measure import overlap_area as oa
    W, H = screen["w"], screen["h"]
    for y in range(0, int(H - h) + 1, 8):
        for x in range(0, int(W - w) + 1, 8):
            cand = {"x": float(x), "y": float(y), "w": float(w), "h": float(h)}
            if any(oa(cand, e) > 0 for e in screen["elements"] + taken):
                continue
            return cand
    return None


def copy_fixes(screens, cur_png, out_dir, rnd, log, rows, orig_dir=None):
    """Refiner, copy only. (1) colour: remap chromatic pixels of each capture to the palette, into a new copy folder.
    (2) names: on 'race' and 'party' screens with no seat names, add the four seat names as COPY LABELS
    (140x28, in free space, inside the screen).
    Every change is logged with the word COPY. The game is not changed."""
    actions = 0
    new_png = cur_png
    failing = {r["rule"] for r in rows if r["pass"] is False}
    if cur_png and "A-01" in failing:
        for c in ae.capture_screens(cur_png):
            rj = rects_for(c["path"])
            if rj and os.path.exists(rj):
                bxs = ae.draw_mask_box(c["path"], os.path.join(out_dir, f"round{rnd}_maskbox_{os.path.basename(c['path'])}"), rj)
                log(f"ROUND {rnd} MASK boxes drawn on copy {os.path.basename(c['path'])}: " + "; ".join(f"{n} ({x},{y}) {w}x{h}" for n, x, y, w, h in bxs))
        newdir = os.path.join(out_dir, f"round{rnd}_png_palette")
        os.makedirs(newdir, exist_ok=True)
        for c in ae.capture_screens(cur_png):
            base = os.path.basename(c["path"])
            rj = rects_for(c["path"])
            if os.path.exists(rj):
                n, mpx = ae.remap_inside_mask(c["path"], os.path.join(newdir, base), rj)
                log(f"ROUND {rnd} REFINE COPY colour remap INSIDE mask {base}: {n} chromatic pixels set to palette, mask {mpx} px (copy only)")
            else:
                n = ae.remap_png(c["path"], os.path.join(newdir, base))
                log(f"ROUND {rnd} REFINE COPY colour remap {base} (NO MASK): {n} chromatic pixels set to palette (copy only)")
            rj_src = rects_for(c["path"])
            if os.path.exists(rj_src):
                import shutil
                shutil.copy(rj_src, os.path.join(newdir, os.path.basename(rj_src)))
            actions += 1
        new_png = newdir
    new_desat = None
    if "A-02" in failing and orig_dir:
        newdir2 = os.path.join(out_dir, f"round{rnd}_png_desat")
        os.makedirs(newdir2, exist_ok=True)
        for c in ae.capture_screens(orig_dir):
            base = os.path.basename(c["path"])
            rj = rects_for(c["path"])
            if os.path.exists(rj):
                n, mpx = ae.grey_outside_mask(c["path"], os.path.join(newdir2, base), rj)
                import shutil
                shutil.copy(rj, os.path.join(newdir2, os.path.basename(rj)))
                log(f"ROUND {rnd} REFINE COPY grey outside mask {base}: {n} chromatic pixels set to grey, mask {mpx} px (copy only)")
                actions += 1
        new_desat = newdir2
    if "N-01" in failing:
        for s_ in screens:
            title = s_["title"].lower()
            if not ("party" in title or "race" in title) or ae.role_names_on(s_):
                continue
            taken = []
            for name in ae.SEATS:
                spot = place_free(s_, 140.0, 28.0, taken)
                if spot is None:
                    log(f"ROUND {rnd} REFINE COPY no free space for {name} on {s_['w']}x{s_['h']} {s_['title']}")
                    continue
                spot.update({"name": f"{name} (copy label)", "inside": True, "fits": True})
                s_["elements"].append(spot)
                taken.append(spot)
            log(f"ROUND {rnd} REFINE COPY visible seat labels added to {s_['w']}x{s_['h']} {s_['title']} (copy only, 140x28, free space, inside screen)")
            actions += 1
    return screens, new_png, actions, new_desat


def serialize(screens):
    lines = []
    for s in screens:
        lines.append(f"{s['w']} x {s['h']} | {s['title']}")
        lines.append("Element | Screen rect | Inside | Text fits")
        for e in s["elements"]:
            lines.append(f"{e['name']} | [P: ({e['x']:.1f}, {e['y']:.1f}), S: ({e['w']:.1f}, {e['h']:.1f})] | "
                         f"{'true' if e['inside'] else 'false'} | {'true' if e['fits'] else 'false'}")
        n = len(measure(s)["overlap_pairs"])
        lines.append(f"Overlaps: {n}")
        lines.append("")
    return "\n".join(lines)


def run(rects_path, out_dir, rounds=5, png_dir=None):
    # Check every input before anything is written: a missing file is an error, never an empty report.
    if not os.path.isfile(rects_path):
        raise InputError(f"rects file not found: {rects_path}")
    with open(rects_path, encoding="utf-8", errors="replace") as f:
        screens = parse(f.read())
    if not screens:
        raise InputError(f"no screen found in {rects_path} (a screen starts with a line like '1280 x 720 | Screen title')")
    if png_dir is not None:
        if not os.path.isdir(png_dir):
            raise InputError(f"capture folder not found: {png_dir}")
        if not ae.capture_screens(png_dir):
            raise InputError(f"no capture named WxH_name.png in {png_dir}")
    generate(lambda m: None)

    os.makedirs(out_dir, exist_ok=True)
    logf = open(os.path.join(out_dir, "run.log"), "w", encoding="utf-8")

    def log(msg):
        print(msg)
        logf.write(msg + "\n")

    log(f"LOOP start: {len(screens)} screen(s) from {rects_path}; max rounds {rounds}")
    final_rows, history = [], []
    cur_png = png_dir
    cur_desat = None
    for rnd in range(1, rounds + 1):
        log(f"--- ROUND {rnd} ---")
        rules, graded, dropped = generate(lambda m: log(f"ROUND {rnd} {m}"))
        tts_path = resolve(rules["sources"]["TTS"]["path"])
        rows = evaluate(screens, graded, log, rnd, cur_png, tts_path, cur_desat, png_dir)
        final_rows = rows
        failing = [r for r in rows if r["pass"] is False]
        history.append({"round": rnd, "under_target": len(failing)})
        log(f"ROUND {rnd} RESULT: {len(failing)} of {len(rows)} row(s) under target (score below 4)")
        if not failing:
            log(f"ROUND {rnd} STOP: every measured row meets the target")
            break
        screens, actions, unfixed = refine(screens, log, rnd)
        screens, cur_png, copy_actions, new_desat = copy_fixes(screens, cur_png, out_dir, rnd, log, rows, png_dir)
        if new_desat:
            cur_desat = new_desat
        if not actions and not copy_actions:
            log(f"ROUND {rnd} STOP: the Refiner has no change left to make; {len(failing)} row(s) stay under target")
            break
    refined_path = os.path.join(out_dir, "refined_rects.txt")
    with open(refined_path, "w", encoding="utf-8") as f:
        f.write(serialize(screens))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        rows_out = [{("meets_target" if k == "pass" else k): v for k, v in r.items()} for r in final_rows]
        json.dump({"input": rects_path.replace(os.sep, "/"), "dropped": dropped, "rows": rows_out, "history": history,
                   "refined_rects": refined_path.replace(os.sep, "/")}, f, indent=2)
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("> CAVEAT: copy fixes show the target. The game build is not changed.\n\n")
        f.write("| rule | size | screen | meets target (score >= 4) | score | reason |\n|---|---|---|---|---|---|\n")
        for r in final_rows:
            tag = "yes" if r["pass"] else ("no" if r["pass"] is False else "not measured")
            f.write(f"| {r['rule']} | {r['size']} | {r['title']} | {tag} | {r['score']} | {r['reason']} |\n")
        if dropped:
            f.write("\n## Dropped rules (quote not verified)\n\n")
            for d in dropped:
                f.write(f"- {d['id']}: {d['source']} ({d['check']})\n")
    logf.close()
    return final_rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("rects")
    ap.add_argument("out")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--png", default=None, help="folder of PNG captures named with WxH")
    a = ap.parse_args()
    utf8_console()
    try:
        rows = run(a.rects, a.out, a.rounds, a.png)
    except InputError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)
    under = sum(1 for r in rows if r["pass"] is False)
    print(f"DONE: {len(rows)} rule-screen rows, {under} under target (score below 4)")
