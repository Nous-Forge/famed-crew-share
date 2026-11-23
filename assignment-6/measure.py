"""Layout measures. Reads a rects.txt (the layout text dump of the game screens) and returns per-screen numbers.

No thresholds live here. Thresholds come from the sourced rule table (style_rules.json),
each with its source file and section.
"""
import re

HEADER = re.compile(r"^(\d+)\s*x\s*(\d+)\s*\|\s*(.+?)\s*$")
ROW = re.compile(
    r"^(?P<name>[^|]+?)\s*\|\s*\[P:\s*\((?P<x>[-\d.]+),\s*(?P<y>[-\d.]+)\),\s*"
    r"S:\s*\((?P<w>[-\d.]+),\s*(?P<h>[-\d.]+)\)\]\s*\|\s*(?P<inside>true|false)\s*\|\s*(?P<fits>true|false)\s*$"
)


def parse(text):
    """Return list of screens: {w, h, title, elements:[{name,x,y,w,h,inside,fits}]}."""
    screens, cur = [], None
    for line in text.splitlines():
        m = HEADER.match(line.strip())
        if m:
            cur = {"w": int(m.group(1)), "h": int(m.group(2)), "title": m.group(3), "elements": []}
            screens.append(cur)
            continue
        r = ROW.match(line.strip())
        if r and cur is not None:
            cur["elements"].append({
                "name": r.group("name").strip(),
                "x": float(r.group("x")), "y": float(r.group("y")),
                "w": float(r.group("w")), "h": float(r.group("h")),
                "inside": r.group("inside") == "true",
                "fits": r.group("fits") == "true",
            })
    return screens


def overlap_area(a, b):
    ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return max(0.0, ix) * max(0.0, iy)


def gap(a, b):
    """Edge gap in px for separated rects; None if they overlap on both axes."""
    hg = max(b["x"] - (a["x"] + a["w"]), a["x"] - (b["x"] + b["w"]))
    vg = max(b["y"] - (a["y"] + a["h"]), a["y"] - (b["y"] + b["h"]))
    seps = [g for g in (hg, vg) if g >= 0]
    return min(seps) if seps else None


def measure(screen):
    els = screen["elements"]
    pairs = []
    for i in range(len(els)):
        for j in range(i + 1, len(els)):
            a, b = els[i], els[j]
            area = overlap_area(a, b)
            if area > 0:
                pairs.append({"a": a["name"], "b": b["name"], "kind": "overlap", "px2": area})
            else:
                g = gap(a, b)
                if g is not None and g < 40:  # neighbours only
                    pairs.append({"a": a["name"], "b": b["name"], "kind": "neighbour", "gap": g})
    sw, sh = screen["w"], screen["h"]
    screen_area = sw * sh
    total_area = sum(e["w"] * e["h"] for e in els)
    left = sum(e["w"] * e["h"] for e in els if e["x"] + e["w"] / 2 < sw / 2)
    right = sum(e["w"] * e["h"] for e in els if e["x"] + e["w"] / 2 >= sw / 2)
    return {
        "size": f"{sw}x{sh}",
        "title": screen["title"],
        "element_count": len(els),
        "overlap_pairs": [p for p in pairs if p["kind"] == "overlap"],
        "neighbour_gaps": [p for p in pairs if p["kind"] == "neighbour"],
        "not_inside": [e["name"] for e in els if (not e["inside"]) or e["x"] < 0 or e["y"] < 0 or e["x"] + e["w"] > sw or e["y"] + e["h"] > sh],
        "not_fitting": [e["name"] for e in els if not e["fits"]],
        "area_ratio": total_area / screen_area if screen_area else 0.0,
        "left_right_ratio": (left / right) if right else None,
    }
