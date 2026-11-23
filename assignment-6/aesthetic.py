"""A6 inputs beyond rects.txt: PNG capture (colour rules), text names (seat rule), TTS save (name rule).

Bands marked FLAGGED are chosen by the Lead Designer. They are NOT in any source; each is listed as an open item
in style_rules.json so the studio can replace it with a sourced value.
"""
import os
import re

from PIL import Image

# GDD v8 review, semantic colour table (REV lines 77-91). Source for the palette values.
PALETTE = ["E8000D", "0B5FD9", "0E9E2A", "8A0FC4", "00A7B5", "C9A200",
           "C06A6A", "6FA87E", "6E95C4", "C2A557"]
FLAGGED_COLOUR_TOLERANCE = 24          # RGB distance. FLAGGED (open O-PALETTE-TOL)
FLAGGED_CHROMA_BANDS = (0.05, 0.20)    # share of chromatic pixels. FLAGGED (open O-CHROMA-BAND)
SEATS = ["Captain", "Pathfinder", "Lorekeeper", "Vaultwarden"]  # DD line 10

_PAL_RGB = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in PALETTE]


def find_png(png_dir, w, h):
    if not png_dir or not os.path.isdir(png_dir):
        return None
    for name in sorted(os.listdir(png_dir)):
        if name.lower().endswith(".png") and f"{w}x{h}" in name:
            return os.path.join(png_dir, name)
    return None


def png_stats(path):
    """Return dict: chroma (share of chromatic pixels), palette_share (share of chromatic pixels within
    FLAGGED_COLOUR_TOLERANCE of a palette colour)."""
    img = Image.open(path).convert("RGB")
    px = img.getdata()
    n = len(px)
    chrom = near = 0
    for r, g, b in px:
        mx, mn = max(r, g, b), min(r, g, b)
        if mx - mn < 16:          # grey-ish: not chromatic
            continue
        chrom += 1
        if any(((r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2) ** 0.5 <= FLAGGED_COLOUR_TOLERANCE
               for pr, pg, pb in _PAL_RGB):
            near += 1
    chroma = chrom / n if n else 0.0
    palette_share = (near / chrom) if chrom else None
    return {"chroma": chroma, "palette_share": palette_share, "pixels": n}


def tts_has(path, name):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as f:
        return name in f.read()


def role_names_on(screen):
    """Names of visible elements only: zero-size elements are not shown in the game and are skipped."""
    names = " ".join(e["name"] for e in screen["elements"] if e["w"] > 0 and e["h"] > 0)
    return [s for s in SEATS if re.search(s, names, re.I)]


def capture_screens(png_dir):
    """One pseudo-screen per PNG capture (WxH in the file name). Title is the file name stem, not a menu."""
    out = []
    if not png_dir or not os.path.isdir(png_dir):
        return out
    for name in sorted(os.listdir(png_dir)):
        m = re.match(r"(\d+)x(\d+)", name)
        if name.lower().endswith(".png") and m:
            out.append({"w": int(m.group(1)), "h": int(m.group(2)), "title": "capture " + os.path.splitext(name)[0],
                        "elements": [], "path": os.path.join(png_dir, name)})
    return out


def remap_png(src, dst):
    """COPY ONLY. Set every chromatic pixel to its nearest palette colour (REV 77-91). Returns pixels changed.
    This changes the copy, not the game. It shows what the colour rule would score after a fix."""
    img = Image.open(src).convert("RGB")
    px = img.load()
    w, h = img.size
    changed = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if max(r, g, b) - min(r, g, b) < 16:
                continue
            best = min(_PAL_RGB, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2)
            if best != (r, g, b):
                px[x, y] = best
                changed += 1
    img.save(dst)
    return changed


def desat_png(src, dst):
    """COPY ONLY. Remove colour from every pixel on the copy (boss and artifact areas are not identified: no names).
    The score then shows the target for A-02, not the game. Returns pixels changed."""
    img = Image.open(src).convert("RGB")
    px = img.load()
    w, h = img.size
    changed = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if max(r, g, b) - min(r, g, b) < 16:
                continue
            k = (r + g + b) // 3
            px[x, y] = (k, k, k)
            changed += 1
    img.save(dst)
    return changed


def masked_stats(png_path, rects_json):
    """Mask from mask_from_rects (Board and Artifacts nodes). Returns inside_palette (share of chromatic pixels
    inside the mask within tolerance, or None) and outside_chroma (share of outside pixels that are chromatic)."""
    import numpy as np
    img = np.asarray(Image.open(png_path).convert("RGB")).astype(int)
    h, w, _ = img.shape
    mask = mask_from_rects(rects_json, w, h)
    mx = img.max(axis=2); mn = img.min(axis=2)
    chrom = (mx - mn) >= 16
    pal = np.array(_PAL_RGB)
    d2 = ((img[:, :, None, :] - pal[None, None, :, :]) ** 2).sum(axis=3)
    near = (np.sqrt(d2.min(axis=2)) <= FLAGGED_COLOUR_TOLERANCE)
    inside_chrom = chrom & mask
    inside_pal = (inside_chrom & near).sum() / inside_chrom.sum() if inside_chrom.sum() else None
    outside = ~mask
    outside_chroma = (chrom & outside).sum() / outside.sum() if outside.sum() else 0.0
    return {"inside_palette": inside_pal, "outside_chroma": float(outside_chroma), "mask_px": int(mask.sum())}


# FLAGGED (Lead Designer, not in source): the fight rects have no boss node on the board. The boss is drawn
# on the Board node (420,56 440x440 in layout units). The old 'boss' tags sat on the left prompt panel and are not used.
BOSS_NODES = {"Board"}
ARTIFACT_NODES = {"Artifacts"}


def mask_boxes(rects_json, png_size=None):
    """Board and Artifacts boxes in capture pixels. The rects are in the game's layout units (the root node).
    When the capture is larger than the layout (1920x1080 shows the 1280x720 layout at 1.5x), the boxes are scaled."""
    import json
    d = json.load(open(rects_json, encoding="utf-8"))
    nodes = d.get("nodes", [])
    fx = fy = 1.0
    if png_size and nodes and nodes[0].get("w") and nodes[0].get("h"):
        fx, fy = png_size[0] / nodes[0]["w"], png_size[1] / nodes[0]["h"]
    boxes = []
    for n in nodes:
        if n.get("name") in BOSS_NODES or n.get("name") in ARTIFACT_NODES:
            boxes.append((n["name"], int(n["x"] * fx), int(n["y"] * fy), int(n["w"] * fx), int(n["h"] * fy)))
    return boxes


def mask_from_rects(rects_json, w, h):
    import numpy as np
    mask = np.zeros((h, w), dtype=bool)
    for name, x, y, bw, bh in mask_boxes(rects_json, (w, h)):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(w, x + bw), min(h, y + bh)
        if x1 > x0 and y1 > y0:
            mask[y0:y1, x0:x1] = True
    return mask


def draw_mask_box(src, dst, rects_json):
    """COPY ONLY, for review: draw the mask boxes on the PNG copy in red. Returns the boxes drawn."""
    from PIL import ImageDraw
    img = Image.open(src).convert("RGB")
    dr = ImageDraw.Draw(img)
    boxes = mask_boxes(rects_json, img.size)
    for name, x, y, bw, bh in boxes:
        dr.rectangle([x, y, x + bw - 1, y + bh - 1], outline=(255, 0, 0), width=3)
    img.save(dst)
    return boxes


def remap_inside_mask(src, dst, rects_json):
    """COPY ONLY. Inside the boss and artifact mask, set each chromatic pixel to its nearest palette colour.
    Returns (pixels changed, mask pixels)."""
    import numpy as np
    img = np.asarray(Image.open(src).convert("RGB")).astype(int)
    h, w, _ = img.shape
    mask = mask_from_rects(rects_json, w, h)
    mx = img.max(axis=2); mn = img.min(axis=2)
    sel = ((mx - mn) >= 16) & mask
    pal = np.array(_PAL_RGB)
    flat = img[sel]
    if flat.size:
        d2 = ((flat[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2)
        img[sel] = pal[d2.argmin(axis=1)]
    Image.fromarray(img.astype("uint8")).save(dst)
    return int(sel.sum()), int(mask.sum())


def grey_outside_mask(src, dst, rects_json):
    """COPY ONLY. Outside the boss and artifact mask, make every chromatic pixel grey. Returns (changed, mask pixels)."""
    import numpy as np
    img = np.asarray(Image.open(src).convert("RGB")).astype(int)
    h, w, _ = img.shape
    mask = mask_from_rects(rects_json, w, h)
    mx = img.max(axis=2); mn = img.min(axis=2)
    sel = ((mx - mn) >= 16) & (~mask)
    k = img.mean(axis=2).astype(int)
    for c in range(3):
        img[:, :, c] = np.where(sel, k, img[:, :, c])
    Image.fromarray(img.astype("uint8")).save(dst)
    return int(sel.sum()), int(mask.sum())
