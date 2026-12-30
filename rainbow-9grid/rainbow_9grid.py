#!/usr/bin/env python3
"""Rainbow 9-Grid: color-harmonized 3x3 photo collage generator."""

import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ANCHORS = [
    ("01", "deep_blue", 225.0),
    ("02", "light_blue", 204.0),
    ("03", "teal", 176.0),
    ("04", "blue_green", 136.0),
    ("05", "lime", 84.0),
    ("06", "gold", 48.0),
    ("07", "warm_yellow", 38.0),
    ("08", "orange", 24.0),
    ("09", "warm_red", 3.0),
]
ANCHOR_HUES = np.array([a[2] for a in ANCHORS], dtype=np.float32)
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
BAD_NAME_WORDS = (
    "screenshot", "screen shot", "screen_shot", "screen-shot", "截图", "屏幕快照",
    "scan", "扫描", "document", "文档", "receipt", "发票", "invoice", "whiteboard",
    "ocr", "slide", "ppt",
)


def hue_distance(h, target):
    return (h - target + 180.0) % 360.0 - 180.0


def srgb_to_lab(rgb):
    arr = np.asarray(rgb, dtype=np.float32) / 255.0
    lin = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
    matrix = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ], dtype=np.float32)
    xyz = lin @ matrix.T
    xyz /= np.array([0.95047, 1.0, 1.08883], dtype=np.float32)
    eps, kappa = 0.008856, 903.3
    f = np.where(xyz > eps, np.cbrt(xyz), (kappa * xyz + 16.0) / 116.0)
    l = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([l, a, b], axis=-1)


ANCHOR_RGB = np.array([
    tuple(int(round(c * 255)) for c in colorsys_hsv_to_rgb(h / 360.0, 0.78, 0.86))
    for h in ANCHOR_HUES
], dtype=np.uint8) if False else None


def hsv_to_rgb_np(h, s, v):
    """Vectorized HSV (degrees, 0..1, 0..1) to RGB (0..1)."""
    h = (h % 360.0) / 60.0
    c = v * s
    x = c * (1.0 - np.abs((h % 2.0) - 1.0))
    m = v - c
    r = np.zeros_like(h)
    g = np.zeros_like(h)
    b = np.zeros_like(h)
    conds = [(0 <= h) & (h < 1), (1 <= h) & (h < 2), (2 <= h) & (h < 3),
             (3 <= h) & (h < 4), (4 <= h) & (h < 5), (5 <= h) <= 6]
    vals = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)]
    for cond, (rr, gg, bb) in zip(conds, vals):
        r = np.where(cond, rr, r)
        g = np.where(cond, gg, g)
        b = np.where(cond, bb, b)
    return np.stack([r + m, g + m, b + m], axis=-1)


ANCHOR_RGB = np.stack([
    (hsv_to_rgb_np(np.array(h, dtype=np.float32), np.array(0.78, dtype=np.float32),
                   np.array(0.88, dtype=np.float32)) * 255.0)
    for h in ANCHOR_HUES
]).astype(np.uint8)
ANCHOR_LAB = srgb_to_lab(ANCHOR_RGB)


def dhash(img):
    small = np.asarray(img.convert("L").resize((9, 8), Image.Resampling.BILINEAR), dtype=np.int16)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def hamming(a, b):
    return (a ^ b).bit_count()


def extract_datetime(img, path):
    try:
        exif = img.getexif()
        raw = exif.get(36867) or exif.get(306)
        if raw:
            return datetime.strptime(str(raw).strip(), "%Y:%m:%d %H:%M:%S")
    except (ValueError, TypeError):
        pass
    m = re.search(r"((?:19|20)\d{2})[-_.年]?(\d{2})[-_.月]?(\d{2})?", path.name)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1), 12, 0)
        except ValueError:
            pass
    return datetime.fromtimestamp(path.stat().st_mtime)


def analyze_image(path, year_filter=None):
    if any(word in path.name.lower() for word in BAD_NAME_WORDS):
        return None, "keyword"
    try:
        with Image.open(path) as raw:
            exif_dt = extract_datetime(raw, path)
            if year_filter is not None and exif_dt.year != year_filter:
                return None, "year"
            img = ImageOps.exif_transpose(raw).convert("RGB")
    except Exception:
        return None, "unreadable"

    w, h = img.size
    if min(w, h) < 0:
        return None, "tiny"
    ratio = w / max(h, 1)
    if ratio >= 1.95 or ratio <= 0.51:
        return None, "aspect"

    sample = img.copy()
    sample.thumbnail((384, 384), Image.Resampling.LANCZOS)
    rgb_u8 = np.asarray(sample)
    hsv = np.asarray(sample.convert("HSV"), dtype=np.float32)
    hue = hsv[..., 0] * (360.0 / 255.0)
    sat = hsv[..., 1] / 255.0
    val = hsv[..., 2] / 255.0
    gray = np.asarray(sample.convert("L"), dtype=np.float32) / 255.0
    gx = np.abs(np.diff(gray, axis=1)).mean()
    gy = np.abs(np.diff(gray, axis=0)).mean()
    grad = float(gx + gy)
    chroma = float(sat.mean())
    near_white = float(((sat < 0.10) & (val > 0.90)).mean())
    if near_white > 0.72 and (grad < 0.035 or chroma < 0.12):
        return None, "document"

    chromatic = (sat >= 0.18) & (val >= 0.12)
    zone_counts = np.zeros(9, dtype=np.float64)
    if chromatic.any():
        ch = hue[chromatic]
        dists = np.abs(hue_distance(ch[:, None], ANCHOR_HUES[None, :]))
        nearest = dists.argmin(axis=1)
        for idx in range(9):
            zone_counts[idx] = float((nearest == idx).sum())
    zone_shares = (zone_counts / float(hue.size)).tolist()

    rgb_small = rgb_u8[::2, ::2].reshape(-1, 3)
    lab = srgb_to_lab(rgb_small)
    weights = 0.15 + 3.0 * chroma
    mean_lab = (lab.mean(axis=0) * weights + lab.mean(axis=0)).tolist() if False else np.average(lab, axis=0, weights=np.clip(sat[::2, ::2].reshape(-1) * 2.0 + 0.2, 0.1, 2.0)).tolist()

    sharpness = float(grad * 1000.0)
    return {
        "path": str(path.resolve()),
        "width": w,
        "height": h,
        "year": exif_dt.year,
        "timestamp": exif_dt.strftime("%Y-%m-%dT%H:%M:%S"),
        "hour_key": exif_dt.strftime("%Y-%m-%dT%H"),
        "month_key": exif_dt.strftime("%Y-%m"),
        "dhash": f"{dhash(img):016x}",
        "zone_shares": [round(v, 6) for v in zone_shares],
        "mean_lab": [round(float(v), 3) for v in mean_lab],
        "mean_sat": round(chroma, 5),
        "sharpness": round(sharpness, 4),
        "exposure": round(float(gray.mean()), 5),
        "richness": round(float(np.std(rgb_u8[..., 0].astype(float) - rgb_u8[..., 1]) +
                            np.std(rgb_u8[..., 2].astype(float) - rgb_u8[..., 1])) * 0.5, 4),
    }, None


def cmd_analyze(args):
    in_dir = Path(args.input)
    records = []
    stats = {"scanned": 0, "kept_after_filters": 0, "duplicates_removed": 0, "filtered": {}}
    for path in sorted(in_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        stats["scanned"] += 1
        rec, reason = analyze_image(path, args.year)
        if rec is None:
            stats["filtered"][reason] = stats["filtered"].get(reason, 0) + 1
            continue
        if min(rec["width"], rec["height"]) < args.min_side:
            stats["filtered"]["min_side"] = stats["filtered"].get("min_side", 0) + 1
            continue
        records.append(rec)

    stats["kept_after_filters"] = len(records)
    records.sort(key=lambda r: (r["sharpness"] * r["width"] * r["height"]), reverse=True)
    kept = []
    kept_hashes = []
    for rec in records:
        hv = int(rec["dhash"], 16)
        if any(hamming(hv, kh) <= 6 for kh in kept_hashes):
            stats["duplicates_removed"] += 1
            continue
        kept.append(rec)
        kept_hashes.append(hv)
    kept.sort(key=lambda r: r["path"])
    payload = {"version": 1, "input": str(in_dir.resolve()), "year": args.year, "stats": stats, "images": kept}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Analyzed {stats['scanned']} files, kept {len(kept)} unique photos -> {out}")


def grid_shape(grid_name, count):
    if grid_name == "auto":
        if count >= 180:
            grid_name = "4x4"
        elif count >= 120:
            grid_name = "3x4"
        elif count >= 81:
            grid_name = "3x3"
        else:
            grid_name = "2x2"
    rows, cols = (int(x) for x in grid_name.split("x"))
    return grid_name, rows, cols


def load_blacklist(path_str):
    if not path_str:
        return []
    p = Path(path_str)
    if not p.exists():
        return []
    return [line.strip().lower() for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")]


def cmd_select(args):
    data = json.loads(Path(args.analysis).read_text(encoding="utf-8"))
    pool = list(data.get("images", []))
    bl = load_blacklist(args.blacklist)
    if bl:
        pool = [r for r in pool if not any(token in r["path"].lower() for token in bl)]
    grid_name, rows, cols = grid_shape(args.grid, len(pool))
    per_slot = rows * cols

    candidates = {aid: [] for aid, _, _ in ANCHORS}
    for rec in pool:
        hue_match = max(range(9), key=lambda i: rec["zone_shares"][i])
        # Primary zone affinity plus global ranking score.
        rec["_quality"] = min(1.0, math.log1p(rec["sharpness"]) / 9.0)
        for idx, (_, _, _) in enumerate(ANCHORS):
            share = rec["zone_shares"][idx]
            fit = share * 4.0 + rec["mean_sat"] * 0.4 + rec["_quality"] * 0.25
            if idx == hue_match:
                fit += 0.8
            candidates[ANCHORS[idx][0]].append((fit, rec["path"], rec))

    scarcity = sorted(ANCHORS, key=lambda a: len(candidates[a[0]]) / max(per_slot, 1))
    used = set()
    hour_counts = {}
    month_counts = {}
    chosen_by_id = {}

    for aid, _, ahue in scarcity:
        entries = sorted(candidates[aid], key=lambda item: item[0], reverse=True)
        selected = []
        for _, path_key, rec in entries:
            if path_key in used:
                continue
            hk, mk = rec["hour_key"], rec["month_key"]
            if hour_counts.get(hk, 0) >= args.per_hour_max or month_counts.get(mk, 0) >= args.per_month_max:
                continue
            selected.append(rec)
            used.add(path_key)
            hour_counts[hk] = hour_counts.get(hk, 0) + 1
            month_counts[mk] = month_counts.get(mk, 0) + 1
            if len(selected) >= per_slot:
                break
        chosen_by_id[aid] = selected

    # Fill any shortfall from unused pool so all 9 blocks stay complete.
    leftovers = [r for r in pool if r["path"] not in used]
    leftovers.sort(key=lambda r: r["mean_sat"] + r["_quality"], reverse=True)
    for aid, _, _ in ANCHORS:
        sel = chosen_by_id[aid]
        for rec in leftovers:
            if len(sel) >= per_slot:
                break
            if rec["path"] not in used:
                sel.append(rec)
                used.add(rec["path"])

    warm_lab = srgb_to_lab(np.array([[[235, 120, 45]]], dtype=np.float32))[0, 0]
    collages = []
    for idx, (aid, label, ahue) in enumerate(ANCHORS):
        sel = chosen_by_id[aid][:per_slot]
        target_lab = ANCHOR_LAB[idx]
        warm_vec = warm_lab - target_lab
        warm_vec = warm_vec / (np.linalg.norm(warm_vec) + 1e-6)

        def warm_proj(rec):
            return float(np.dot(np.array(rec["mean_lab"]) - target_lab, warm_vec))

        # Ascending projection places warmer Lab tones toward the bottom-right.
        sel.sort(key=warm_proj)
        cells = []
        for j, rec in enumerate(sel, 1):
            clean = {k: v for k, v in rec.items() if not k.startswith("_")}
            clean["label"] = f"{aid}-{j:02d}"
            cells.append(clean)
        collages.append({"id": aid, "name": label, "hue": ahue, "cells": cells})

    selection = {"grid": grid_name, "rows": rows, "cols": cols, "collages": collages}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(selection, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.review:
        render_review(selection, Path(args.review))
    print(f"Selected {sum(len(c['cells']) for c in collages)} photos ({grid_name}) -> {out}")


def render_review(selection, out_path):
    rows, cols = selection["rows"], selection["cols"]
    block_w, block_h, pad = 480, 420, 12
    canvas = Image.new("RGB", (block_w * 3, block_h * 3), (245, 245, 245))
    draw = ImageDraw.Draw(canvas)
    for b_idx, block in enumerate(selection["collages"]):
        bx, by = (b_idx % 3) * block_w, (b_idx // 3) * block_h
        draw.rectangle((bx, by, bx + block_w - 1, by + block_h - 1), fill=(255, 255, 255))
        cell_w = (block_w - pad * (cols + 1)) // cols
        cell_h = (block_h - 28 - pad * (rows + 1)) // rows
        draw.text((bx + pad, by + 6), f"{block['id']} ({block['hue']:.0f} deg)", fill=(30, 30, 30))
        for i, cell in enumerate(block["cells"]):
            r, c = divmod(i, cols)
            x0 = bx + pad + c * (cell_w + pad)
            y0 = by + 26 + pad + r * (cell_h + pad)
            try:
                with Image.open(cell["path"]) as im:
                    thumb = ImageOps.fit(im.convert("RGB"), (cell_w, cell_h), Image.Resampling.LANCZOS)
                    canvas.paste(thumb, (x0, y0))
            except Exception:
                draw.rectangle((x0, y0, x0 + cell_w, y0 + cell_h), fill=(220, 220, 220))
            draw.rectangle((x0, y0, x0 + 44, y0 + 15), fill=(0, 0, 0))
            draw.text((x0 + 3, y0 + 2), cell["label"], fill=(255, 255, 255))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)


def sliding_window_box(w, h, tw, th):
    """Yield candidate crop boxes (left, upper, right, lower) for protect-subject scoring."""
    target_ratio = tw / max(th, 1)
    src_ratio = w / max(h, 1)
    if src_ratio > target_ratio:
        base_h = float(h)
        base_w = h * target_ratio
    else:
        base_w = float(w)
        base_h = w / target_ratio
    boxes = []
    for scale in (0.84, 0.92, 1.00):
        cw, ch = base_w * scale, base_h * scale
        max_x, max_y = max(0.0, w - cw), max(0.0, h - ch)
        for fy in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0):
            for fx in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0):
                x0, y0 = max_x * fx, max_y * fy
                boxes.append((int(round(x0)), int(round(y0)),
                              int(round(x0 + cw)), int(round(y0 + ch)), scale))
    return boxes


def score_crop(img, box, target_hue):
    x0, y0, x1, y1, scale = box
    patch = img.crop((x0, y0, x1, y1))
    patch.thumbnail((96, 96), Image.Resampling.BILINEAR)
    hsv = np.asarray(patch.convert("HSV"), dtype=np.float32)
    hue = hsv[..., 0] * (360.0 / 255.0)
    sat = hsv[..., 1] / 255.0
    val = hsv[..., 2] / 255.0
    affinity = np.exp(-(hue_distance(hue, target_hue) / 26.0) ** 2) * sat
    neutral = float(((sat < 0.12) & (val > 0.25)).mean())
    dark = float((val < 0.22).mean())
    gray = val
    edge = float((np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) * 4.0)
    cx, cy = (x0 + x1) * 0.5 / img.width, (y0 + y1) * 0.5 / img.height
    center_bonus = 1.0 - min(1.0, math.hypot(cx - 0.5, cy - 0.5) * 2.0)
    score = (float(affinity.mean()) * 0.85 - neutral * 0.35 - dark * 0.25
             + min(edge, 1.0) * 0.32 + scale * 0.22 + center_bonus * 0.14)
    return score


def enhance_image(img, mode, target_hue):
    if mode == "none":
        return img
    arr = np.asarray(img, dtype=np.float32) / 255.0
    if mode == "gentle":
        # Lift shadows gently without washing out blacks, contrast 1.06, saturation +22%.
        arr = arr + (1.0 - arr) * 0.09 * (1.0 - arr) ** 2
        arr = (arr - 0.5) * 1.06 + 0.5
        arr = np.clip(arr, 0.0, 1.0)
        out = Image.fromarray((arr * 255.0).round().astype(np.uint8), "RGB")
        hsv = np.asarray(out.convert("HSV"), dtype=np.float32)
        s = hsv[..., 1] / 255.0
        s = np.clip(s + (0.22 * s * (1.0 - s) * 2.0), 0.0, 1.0)
        hsv[..., 1] = s * 255.0
        return Image.fromarray(hsv.round().astype(np.uint8), "HSV").convert("RGB")

    # Stylized V4 color harmonization.
    arr = arr + (1.0 - arr) * 0.06 * (1.0 - arr) ** 2
    arr = np.clip((arr - 0.5) * 1.07 + 0.5, 0.0, 1.0)
    base = Image.fromarray((arr * 255.0).round().astype(np.uint8), "RGB")
    hsv = np.asarray(base.convert("HSV"), dtype=np.float32)
    hue = hsv[..., 0] * (360.0 / 255.0)
    s = hsv[..., 1] / 255.0
    v = hsv[..., 2] / 255.0
    affinity = np.exp(-(hue_distance(hue, target_hue) / 30.0) ** 2)

    # Pull target-compatible hues toward the anchor hue (0.42..0.48 strength).
    pull = 0.42 + 0.06 * affinity.mean()
    shift = hue_distance(target_hue, hue) * pull * affinity
    hue = (hue + shift) % 360.0

    # Boost related tones naturally, retain unrelated colors at 0.30..0.38.
    retain = 0.30 + 0.08 * (1.0 - affinity.mean())
    sat_factor = retain + (1.0 - retain) * affinity
    sat_factor *= 1.0 + (0.42 + 0.10 * affinity.mean()) * affinity * (1.0 - s) * 0.45
    s = np.clip(s * sat_factor, 0.0, 1.0)
    new_rgb = hsv_to_rgb_np(hue, s, v)
    # Blend softly for lower-saturation regions to avoid noisy color shifts.
    mask = np.clip(s * 2.2 + affinity * 0.35, 0.0, 1.0)[..., None]
    orig = np.asarray(base, dtype=np.float32) / 255.0
    blended = orig * (1.0 - mask) + new_rgb * mask

    # Midtone soft-light color veil; preserve pure highlights and shadow detail.
    luma = 0.2126 * blended[..., 0] + 0.7152 * blended[..., 1] + 0.0722 * blended[..., 2]
    mid_mask = np.clip(4.0 * luma * (1.0 - luma), 0.0, 1.0)
    mid_mask *= ((luma > 0.12) & (luma < 0.90)).astype(np.float32)
    veil_strength = (0.13 + 0.05 * affinity.mean()) * mid_mask[..., None]
    veil_rgb = hsv_to_rgb_np(np.array(target_hue, dtype=np.float32),
                             np.array(0.72, dtype=np.float32), np.array(0.88, dtype=np.float32))
    soft = np.where(veil_rgb < 0.5, 2.0 * blended * veil_rgb, 1.0 - 2.0 * (1.0 - blended) * (1.0 - veil_rgb))
    out = blended * (1.0 - veil_strength) + soft * veil_strength
    return Image.fromarray((np.clip(out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB")


CONTINUOUS_STOPS_T = np.array([0.00, 0.28, 0.52, 0.76, 1.00], dtype=np.float32)
CONTINUOUS_STOPS_RGB = np.array([
    [0.14, 0.28, 0.66],  # Deep twilight blue
    [0.20, 0.66, 0.78],  # Cerulean teal
    [0.72, 0.80, 0.36],  # Soft luminous sage-gold
    [0.96, 0.56, 0.22],  # Sunset amber-orange
    [0.86, 0.22, 0.26],  # Warm crimson red
], dtype=np.float32)
CONTINUOUS_STOPS_H = np.array([224.0, 192.0, 82.0, 28.0, 3.0], dtype=np.float32)


def interp_continuous_gradient(t_map):
    t = np.clip(t_map, 0.0, 1.0)
    rgb = np.zeros(t.shape + (3,), dtype=np.float32)
    h0 = np.zeros_like(t)
    for k in range(len(CONTINUOUS_STOPS_T) - 1):
        t0, t1 = CONTINUOUS_STOPS_T[k], CONTINUOUS_STOPS_T[k + 1]
        mask = (t >= t0) & (t <= t1 if k == len(CONTINUOUS_STOPS_T) - 2 else t < t1)
        if not np.any(mask):
            continue
        u = (t[mask] - t0) / (t1 - t0)
        u = u * u * (3.0 - 2.0 * u)
        for c in range(3):
            rgb[..., c][mask] = CONTINUOUS_STOPS_RGB[k, c] * (1.0 - u) + CONTINUOUS_STOPS_RGB[k + 1, c] * u
        h0[mask] = (CONTINUOUS_STOPS_H[k] * (1.0 - u) + CONTINUOUS_STOPS_H[k + 1] * u) % 360.0
    return rgb, h0


def apply_continuous_grade(im, gx0, gy0, cw, ch, full_size):
    """V5 pixel-level diagonal continuous gradient across the full 3x3 canvas."""
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = np.clip(arr + ((1.0 - arr) ** 2.2) * 0.075, 0.0, 1.0)
    arr = np.clip(0.5 + (arr - 0.5) * 1.06, 0.0, 1.0)

    xs = (np.arange(cw, dtype=np.float32) + gx0) / float(full_size)
    ys = (np.arange(ch, dtype=np.float32) + gy0) / float(full_size)
    t_map = np.clip(0.50 * xs[None, :] + 0.50 * ys[:, None], 0.0, 1.0)
    tint_rgb, h0_map = interp_continuous_gradient(t_map)

    hsv = np.asarray(Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), "RGB").convert("HSV"), dtype=np.float32)
    h = hsv[..., 0] * (360.0 / 255.0)
    s = hsv[..., 1] / 255.0
    v = hsv[..., 2] / 255.0
    diff = ((h0_map - h + 540.0) % 360.0) - 180.0
    affinity = np.exp(-((np.abs(diff) / 48.0) ** 2))
    pull_w = 0.40 * affinity * np.clip(s * 2.0, 0.0, 1.0)
    h_new = (h + diff * pull_w) % 360.0
    s_target = np.clip(s * (1.0 + 0.40 * (1.0 - 0.45 * s)), 0.0, 0.92)
    s_new = affinity * s_target + (1.0 - affinity) * (s * 0.42)
    v_new = np.clip(v + affinity * 0.03 * (1.0 - v), 0.0, 1.0)

    graded = hsv_to_rgb_np(h_new, s_new, v_new)
    lum = 0.299 * graded[..., 0] + 0.587 * graded[..., 1] + 0.114 * graded[..., 2]
    mid_mask = np.sin(np.pi * np.clip(lum, 0.0, 1.0))[..., None]
    veil_w = 0.27 * mid_mask
    blended = np.clip(graded * 0.52 + tint_rgb * 0.68, 0.0, 1.0)
    out = np.clip(graded * (1.0 - veil_w) + blended * veil_w, 0.0, 1.0)
    return Image.fromarray((out * 255.0 + 0.5).astype(np.uint8), "RGB")


def render_collage(cells, rows, cols, size, gap, hue, enhance_mode, out_path, quality,
                   mode="tile", tile_index=0):
    canvas = Image.new("RGB", (size, size), (255, 255, 255))
    avail_w = size - gap * (cols - 1)
    avail_h = size - gap * (rows - 1)
    base_cw, rem_w = divmod(avail_w, cols)
    base_ch, rem_h = divmod(avail_h, rows)
    widths = [base_cw + (1 if i < rem_w else 0) for i in range(cols)]
    heights = [base_ch + (1 if i < rem_h else 0) for i in range(rows)]
    xs, ys = [0], [0]
    for i in range(cols - 1):
        xs.append(xs[-1] + widths[i] + gap)
    for i in range(rows - 1):
        ys.append(ys[-1] + heights[i] + gap)
    xs[-1] = size - widths[-1]
    ys[-1] = size - heights[-1]

    tr, tc = divmod(tile_index, 3)
    tile_gx0, tile_gy0 = tc * size, tr * size
    full_size = size * 3

    for idx, cell in enumerate(cells[:rows * cols]):
        r, c = divmod(idx, cols)
        tw, th = widths[c], heights[r]
        with Image.open(cell["path"]) as raw:
            img = ImageOps.exif_transpose(raw).convert("RGB")
        best_box = max(sliding_window_box(img.width, img.height, tw, th),
                       key=lambda b: score_crop(img, b, hue))
        cropped = img.crop(best_box[:4]).resize((tw, th), Image.Resampling.LANCZOS)
        if mode == "continuous" and enhance_mode != "none":
            cropped = apply_continuous_grade(cropped, tile_gx0 + xs[c], tile_gy0 + ys[r], tw, th, full_size)
        else:
            cropped = enhance_image(cropped, enhance_mode, hue)
        canvas.paste(cropped, (xs[c], ys[r]))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=quality, subsampling=0, exif=b"")
    return out_path


def cmd_render(args):
    selection = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, cols = selection["rows"], selection["cols"]
    rendered = []
    for t_idx, block in enumerate(selection["collages"]):
        out_path = out_dir / f"{block['id']}.jpg"
        render_collage(block["cells"], rows, cols, args.size, args.gap, block["hue"],
                       args.enhance, out_path, args.quality, mode=args.mode, tile_index=t_idx)
        rendered.append(out_path)

    preview_arg = Path(args.preview)
    preview_path = preview_arg if preview_arg.is_absolute() or preview_arg.parent != Path(".") else out_dir / preview_arg
    gap = 18
    avail = args.size - gap * 2
    cell = avail // 3
    sizes = [cell, cell, avail - cell * 2]
    offsets = [0, cell + gap, cell * 2 + gap * 2]
    preview = Image.new("RGB", (args.size, args.size), (245, 245, 245))
    for i, p in enumerate(rendered):
        r, c = divmod(i, 3)
        with Image.open(p) as im:
            tile = im.resize((sizes[c], sizes[r]), Image.Resampling.LANCZOS)
            preview.paste(tile, (offsets[c], offsets[r]))
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    preview.save(preview_path, format="JPEG", quality=args.quality, subsampling=0, exif=b"")
    print(f"Rendered 9 collages and preview -> {out_dir}")


def run_pipeline(args):
    in_dir = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    analysis_path = out_dir / "analysis.json"
    selection_path = out_dir / "selection.json"

    analyze_args = argparse.Namespace(input=str(in_dir), out=str(analysis_path),
                                      year=args.year, min_side=args.min_side)
    cmd_analyze(analyze_args)
    select_args = argparse.Namespace(analysis=str(analysis_path), out=str(selection_path),
                                     review=None, grid=args.grid, blacklist=args.blacklist,
                                     per_hour_max=1, per_month_max=4)
    cmd_select(select_args)
    render_args = argparse.Namespace(selection=str(selection_path), out_dir=str(out_dir),
                                     size=args.size, gap=args.gap, enhance=args.enhance,
                                     mode=args.mode, preview="preview_9grid.jpg", quality=95)
    cmd_render(render_args)


def build_parser():
    parser = argparse.ArgumentParser(description="Rainbow 9-Grid photo collage generator")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("analyze", help="Scan and score candidate photos")
    p.add_argument("--input", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--year", type=int, default=None)
    p.add_argument("--min-side", type=int, default=600)
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("select", help="Assign photos to 9 hue blocks")
    p.add_argument("--analysis", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--review", default=None)
    p.add_argument("--grid", choices=["auto", "2x2", "3x3", "3x4", "4x4"], default="auto")
    p.add_argument("--blacklist", default=None)
    p.add_argument("--per-hour-max", type=int, default=1)
    p.add_argument("--per-month-max", type=int, default=4)
    p.set_defaults(func=cmd_select)

    p = sub.add_parser("render", help="Render harmonized collage JPEGs")
    p.add_argument("--selection", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--size", type=int, default=1800)
    p.add_argument("--gap", type=int, default=1)
    p.add_argument("--enhance", choices=["none", "gentle", "stylized"], default="stylized")
    p.add_argument("--mode", choices=["tile", "continuous"], default="tile",
                   help="tile: 9 discrete hue blocks (V4); continuous: seamless diagonal canvas gradient (V5)")
    p.add_argument("--preview", default="preview_9grid.jpg")
    p.add_argument("--quality", type=int, default=95)
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("run", help="Run analyze -> select -> render")
    p.add_argument("--input", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--year", type=int, default=None)
    p.add_argument("--min-side", type=int, default=600)
    p.add_argument("--grid", choices=["auto", "2x2", "3x3", "3x4", "4x4"], default="auto")
    p.add_argument("--size", type=int, default=1800)
    p.add_argument("--gap", type=int, default=1)
    p.add_argument("--enhance", choices=["none", "gentle", "stylized"], default="stylized")
    p.add_argument("--mode", choices=["tile", "continuous"], default="tile",
                   help="tile: 9 discrete hue blocks (V4); continuous: seamless diagonal canvas gradient (V5)")
    p.add_argument("--blacklist", default=None)
    p.set_defaults(func=run_pipeline)
    return parser


def main():
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
