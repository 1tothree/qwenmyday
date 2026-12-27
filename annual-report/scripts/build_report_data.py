# -*- coding: utf-8 -*-
"""Scan a local media folder (phone, camera, or AI glasses) and export anonymized report stats.

Read-only: skips .trashed-* and soft-duplicate "(1)" files without touching originals.
Timestamp priority: EXIF DateTimeOriginal/DateTime -> filename regex -> file mtime.
Outputs JSON (and optional JS `window.QUARK_DATA = window.REPORT_DATA = ...;`) for H5 & HyperFrames templates.
"""
import argparse
import colorsys
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from PIL import Image

try:
    import pillow_heif  # Optional: enables .heic decoding for iPhone photos

    pillow_heif.register_heif_opener()
except Exception:
    pass

RASTER_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".hif"}
RAW_EXTS = {
    ".dng",                    # Universal / DJI / Leica / Hasselblad exports / ProRAW
    ".arw", ".srf", ".sr2",    # Sony Alpha / Cyber-shot
    ".cr3", ".cr2", ".crw",    # Canon EOS R / DSLR / legacy
    ".nef", ".nrw",            # Nikon Z / D-series / Coolpix
    ".3fr", ".fff",            # Hasselblad X / H / Phocus
    ".raf", ".rw2", ".orf",    # Fujifilm / Panasonic / OM System
}
IMG_EXTS = RASTER_EXTS | RAW_EXTS
VID_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".mts", ".m2ts"}
# Companion / sidecar extensions (e.g. DJI .lrf/.srt, iPhone .aae, Adobe .xmp, Sony .xml) are ignored automatically.

PERIOD_DEFS = [
    ("早晨", "05–08", [5, 6, 7]),
    ("上午", "08–11", [8, 9, 10]),
    ("中午", "11–14", [11, 12, 13]),
    ("下午", "14–18", [14, 15, 16, 17]),
    ("晚上", "18–22", [18, 19, 20, 21]),
    ("深夜", "22–05", [22, 23, 0, 1, 2, 3, 4]),
]

SEASON_MONTHS = {
    "spring": {3, 4, 5},
    "summer": {6, 7, 8},
    "autumn": {9, 10, 11},
    "winter": {12, 1, 2},
}

HUE_NAMES = [
    ("绯红", "#e85d6f"), ("暖橙", "#f28c4b"), ("琥珀", "#f2b84b"),
    ("青柠", "#b4d658"), ("森绿", "#4db87a"), ("薄荷", "#4cc9b0"),
    ("天青", "#4db8e8"), ("蔚蓝", "#4c88e8"), ("靛紫", "#6b6be8"),
    ("暮紫", "#9d6be8"), ("樱粉", "#d96bc0"), ("玫瑰", "#e86b99"),
]

# 1) YYYYMMDD_HHMMSS / YYYY-MM-DD HHMMSS / YYYY-MM-DD_HH-MM-SS (IMG_, VID_, SVID_, PXL_, PRO_VID_)
RE_FMT1 = re.compile(
    r"(?<!\d)(20\d{2})[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])[_ -]+"
    r"([01]\d|2[0-3])[-_]?([0-5]\d)[-_]?([0-5]\d)"
)
# 2) Compact 14+ digits: DJI_YYYYMMDDhhmmss_XXXX_D, WeChat 微信图片_YYYYMMDDhhmmss, Quark/Android ms
RE_FMT_COMPACT = re.compile(
    r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])([01]\d|2[0-3])([0-5]\d)([0-5]\d)"
)
# 3) Minute-precision: YYYY_MM_DD_HH_MM_IMG_xxxx
RE_FMT2 = re.compile(r"(?<!\d)(20\d{2})[-_](0[1-9]|1[0-2])[-_](0[1-9]|[12]\d|3[01])[-_ ]([01]\d|2[0-3])[-_]([0-5]\d)(?!\d)")
# 4) 13-digit Unix millisecond timestamp (2017-2033): Huawei/Android saved images e.g. 1693440480648.png.jpg
RE_UNIX_MS = re.compile(r"(?<!\d)(1[5-9]\d{11}|20\d{11})(?!\d)")
RE_DUP_PAREN = re.compile(r"\s*\(\d+\)")


def default_festivals(year: int):
    items = [
        (f"{year}-01-01", "元旦跨年"),
        (f"{year}-02-14", "情人节"),
        (f"{year}-05-01", "五一劳动节"),
        (f"{year}-06-01", "六一儿童节"),
        (f"{year}-10-01", "国庆节"),
    ]
    if year == 2026:
        items.extend([("2026-02-16", "除夕"), ("2026-02-17", "春节初一")])
    return sorted(items, key=lambda x: x[0])


def parse_dt(name: str):
    for pat in (RE_FMT1, RE_FMT_COMPACT):
        m = pat.search(name)
        if m:
            y, mo, d, h, mi, s = map(int, m.groups())
            try:
                dt = datetime(y, mo, d, h, mi, s)
                if dt.year >= 2005:  # ignore bogus 2000-01-01 clock-reset files
                    return dt
            except ValueError:
                pass
    m = RE_FMT2.search(name)
    if m:
        y, mo, d, h, mi = map(int, m.groups())
        try:
            dt = datetime(y, mo, d, h, mi, 0)
            if dt.year >= 2005:
                return dt
        except ValueError:
            pass
    m = RE_UNIX_MS.search(name)
    if m:
        try:
            ms = int(m.group(1))
            if 1500000000000 <= ms <= 2100000000000:
                return datetime.fromtimestamp(ms / 1000.0)
        except (ValueError, OSError):
            pass
    return None


def largest_remainder_pct(counts_dict):
    total = sum(counts_dict.values()) or 1
    exact = {k: (v * 100.0 / total) for k, v in counts_dict.items()}
    floored = {k: int(exact[k]) for k in counts_dict}
    rem = 100 - sum(floored.values())
    order = sorted(counts_dict.keys(), key=lambda k: (exact[k] - floored[k]), reverse=True)
    for i in range(rem):
        floored[order[i]] += 1
    return floored


def extract_colors(photo_paths, max_samples=220):
    if not photo_paths:
        return {"samples": 0, "top_hue": None, "hues": [], "palette": []}
    step = max(1, len(photo_paths) // max_samples)
    sampled = photo_paths[::step][:max_samples]
    hue_hist = [0] * 12
    buckets = Counter()
    ok = 0
    for p in sampled:
        try:
            with Image.open(p) as im:
                im = im.convert("RGB").resize((16, 16))
                pixels = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
            for r, g, b in pixels:
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                if s >= 0.18 and v >= 0.16:
                    hue_hist[int(h * 12) % 12] += 1
                    buckets[((r // 32) * 32 + 16, (g // 32) * 32 + 16, (b // 32) * 32 + 16)] += 1
            ok += 1
        except Exception:
            continue

    total_hue = sum(hue_hist) or 1
    hues = [
        {
            "name": HUE_NAMES[i][0],
            "hex": HUE_NAMES[i][1],
            "count": hue_hist[i],
            "pct": round(hue_hist[i] * 100.0 / total_hue, 1),
        }
        for i in range(12)
    ]
    palette = []
    for (r, g, b), _ in buckets.most_common(60):
        if all(((r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2) ** 0.5 > 52 for (pr, pg, pb) in palette):
            palette.append((r, g, b))
        if len(palette) >= 8:
            break
    top_hue = max(hues, key=lambda x: x["count"]) if hues else None
    return {
        "samples": ok,
        "top_hue": top_hue,
        "hues": hues,
        "palette": [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in palette],
    }


def parse_exif_dt(raw: str):
    if not raw or not isinstance(raw, str):
        return None
    raw = raw.strip().split("\x00")[0].strip()
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d %H:%M"):
        try:
            return datetime.strptime(raw[:19], fmt)
        except ValueError:
            continue
    return None


def read_exif_meta(path: Path):
    """Best-effort read EXIF capture time & camera model without extra dependencies."""
    dt = None
    model = ""
    try:
        with Image.open(path) as im:
            exif = im.getexif()
            if not exif:
                return None, ""
            exif_ifd = exif.get_ifd(0x8769) if hasattr(exif, "get_ifd") else {}
            raw_dt = (
                exif_ifd.get(36867)  # DateTimeOriginal
                or exif_ifd.get(36868)  # DateTimeDigitized
                or exif.get(306)  # DateTime
            )
            dt = parse_exif_dt(raw_dt)
            make = str(exif.get(271) or "").strip().strip("\x00")
            mdl = str(exif.get(272) or "").strip().strip("\x00")
            if mdl and make and make.lower() not in mdl.lower():
                model = f"{make} {mdl}".strip()
            else:
                model = mdl or make
    except Exception:
        return None, ""
    return dt, model


def build_data(src_dir: Path, year: int, max_samples: int, include_source_path: bool = False, device_label: str = "", filter_year: bool = False):
    all_files = [p for p in src_dir.rglob("*") if p.is_file()]
    media_raw = [p for p in all_files if p.suffix.lower() in (IMG_EXTS | VID_EXTS)]
    media_raw.sort(
        key=lambda p: (
            1 if p.name.startswith(".trashed-") else 0,
            1 if RE_DUP_PAREN.search(p.stem) else 0,
            p.name,
        )
    )

    trashed_cnt = dup_cnt = 0
    dt_source_counts = Counter()
    model_counts = Counter()
    seen_keys = set()
    clean = []
    for p in media_raw:
        if p.name.startswith(".trashed-"):
            trashed_cnt += 1
            continue
        ext = p.suffix.lower()
        is_vid = ext in VID_EXTS
        size = p.stat().st_size
        norm_stem = RE_DUP_PAREN.sub("", p.stem).lower()
        key = (ext, norm_stem, size)
        if key in seen_keys:
            dup_cnt += 1
            continue
        seen_keys.add(key)
        exif_dt, exif_model = (None, "") if is_vid else read_exif_meta(p)
        if exif_model:
            model_counts[exif_model] += 1
        if exif_dt is not None:
            dt, dt_src = exif_dt, "exif"
        else:
            fn_dt = parse_dt(p.name)
            if fn_dt is not None:
                dt, dt_src = fn_dt, "filename"
            else:
                dt, dt_src = datetime.fromtimestamp(p.stat().st_mtime), "mtime"
        if filter_year and dt.year != year:
            continue
        dt_source_counts[dt_src] += 1
        clean.append({
            "path": p,
            "name": p.name,
            "ext": ext,
            "is_vid": is_vid,
            "size": size,
            "dt": dt,
            "dt_src": dt_src,
            "model": exif_model,
        })

    photos = [x for x in clean if not x["is_vid"]]
    videos = [x for x in clean if x["is_vid"]]
    dated = [x for x in clean if x["dt"] is not None]
    dated_photos = [x for x in photos if x["dt"] is not None]

    total_bytes = sum(x["size"] for x in clean)
    photo_bytes = sum(x["size"] for x in photos)
    video_bytes = sum(x["size"] for x in videos)

    season_counts = {k: 0 for k in ("spring", "summer", "autumn", "winter")}
    for x in dated_photos:
        mo = x["dt"].month
        for sk, ms in SEASON_MONTHS.items():
            if mo in ms:
                season_counts[sk] += 1
                break
    season_ratios = largest_remainder_pct(season_counts)

    daily = Counter(x["dt"].strftime("%Y-%m-%d") for x in dated)
    sorted_dates = sorted(daily.keys())
    max_streak = cur = 0
    streak_start = streak_end = best_start = best_end = ""
    prev_dt = None
    for ds in sorted_dates:
        d = datetime.strptime(ds, "%Y-%m-%d")
        if prev_dt and (d - prev_dt).days == 1:
            cur += 1
            streak_end = ds
        else:
            cur = 1
            streak_start = streak_end = ds
        if cur > max_streak:
            max_streak, best_start, best_end = cur, streak_start, streak_end
        prev_dt = d

    top_5_days = [{"date": d, "count": c} for d, c in daily.most_common(5)]
    weekday_cnt = sum(1 for x in dated if x["dt"].weekday() < 5)
    weekend_cnt = len(dated) - weekday_cnt

    monthly = Counter(x["dt"].strftime("%Y-%m") for x in dated)
    months_ordered = [f"{year - 1}-12"] + [f"{year}-{m:02d}" for m in range(1, 12)]
    monthly_list = [{"month": m, "count": monthly.get(m, 0)} for m in months_ordered]
    peak_month = max(monthly_list, key=lambda x: x["count"])

    hours_24_photos = [0] * 24
    for x in dated_photos:
        hours_24_photos[x["dt"].hour] += 1
    peak_hour = max(range(24), key=lambda h: hours_24_photos[h])
    periods_6 = [
        {"key": k, "range": r, "count": sum(hours_24_photos[h] for h in hs)}
        for k, r, hs in PERIOD_DEFS
    ]

    late_items = [x for x in dated if x["dt"].hour >= 23 or x["dt"].hour < 5]
    in_year = sorted([x for x in dated if x["dt"].year == year], key=lambda x: x["dt"])
    first_in_year = in_year[0] if in_year else None
    midnight_items = sorted([x for x in dated if x["dt"].hour == 0], key=lambda x: (x["dt"].minute, x["dt"].second))
    earliest_midnight = midnight_items[0] if midnight_items else None

    festival_list = [
        {"date": fdate, "name": fname, "count": daily.get(fdate, 0)}
        for fdate, fname in default_festivals(year)
        if daily.get(fdate, 0) > 0
    ]

    roll_cnt = sum(1 for x in clean if "_roll" in x["name"].lower())
    pitch_cnt = sum(1 for x in clean if "_pitch" in x["name"].lower())
    hw_mode = "glasses" if (roll_cnt + pitch_cnt) > 0 else "generic"
    top_models = [{"name": m, "count": c} for m, c in model_counts.most_common(5)]
    resolved_label = (device_label or "").strip() or (top_models[0]["name"] if top_models else "年度影像")
    minute_counts = Counter(x["dt"].strftime("%Y-%m-%d %H:%M") for x in dated_photos)
    burst_min, burst_cnt = minute_counts.most_common(1)[0] if minute_counts else ("", 0)
    top_vids = sorted(videos, key=lambda x: x["size"], reverse=True)[:3]

    color_candidates = [x["path"] for x in photos if x["ext"] in RASTER_EXTS] or [x["path"] for x in photos]
    colors = extract_colors(color_candidates, max_samples=max_samples)

    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "year": year,
        "source_dir": str(src_dir) if include_source_path else "<LOCAL_MEDIA_DIR>",
        "meta": {
            "device_label": resolved_label,
            "hw_mode": hw_mode,
            "dt_sources": dict(dt_source_counts),
            "top_models": top_models,
        },
        "dedup": {
            "raw_media": len(media_raw),
            "trashed_skipped": trashed_cnt,
            "duplicate_skipped": dup_cnt,
            "clean_total": len(clean),
        },
        "overview": {
            "photos": len(photos),
            "videos": len(videos),
            "total_gb": round(total_bytes / (1024 ** 3), 2),
            "photo_gb": round(photo_bytes / (1024 ** 3), 2),
            "video_gb": round(video_bytes / (1024 ** 3), 2),
            "active_days": len(sorted_dates),
            "first_date": sorted_dates[0] if sorted_dates else "",
            "last_date": sorted_dates[-1] if sorted_dates else "",
            "weekday_count": weekday_cnt,
            "weekend_count": weekend_cnt,
            "weekday_pct": round(weekday_cnt * 100.0 / max(1, len(dated)), 1),
        },
        "seasons": {"counts": season_counts, "ratios": season_ratios},
        "calendar": {
            "daily": dict(sorted(daily.items())),
            "max_streak": max_streak,
            "streak_start": best_start,
            "streak_end": best_end,
            "top_5_days": top_5_days,
            "monthly": monthly_list,
            "peak_month": peak_month,
        },
        "time": {
            "photos_dated": len(dated_photos),
            "hours_24": hours_24_photos,
            "peak_hour": peak_hour,
            "peak_hour_count": hours_24_photos[peak_hour],
            "periods_6": periods_6,
        },
        "moments": {
            "late_night_count": len(late_items),
            "first_year_time": first_in_year["dt"].strftime("%Y-%m-%d %H:%M:%S") if first_in_year else "",
            "earliest_midnight_time": earliest_midnight["dt"].strftime("%Y-%m-%d %H:%M:%S") if earliest_midnight else "",
            "festivals": festival_list,
        },
        "hardware": {
            "mode": hw_mode,
            "roll_count": roll_cnt,
            "pitch_count": pitch_cnt,
            "max_burst_minute": burst_min,
            "max_burst_count": burst_cnt,
            "top_videos": [{"name": v["name"], "mb": round(v["size"] / (1024 ** 2), 1)} for v in top_vids],
            "top_models": top_models,
        },
        "colors": colors,
        "scenes": None,  # Reserved slot for optional offline AI scene tagging
    }


def main():
    ap = argparse.ArgumentParser(description="Build annual report stats JSON/JS from any local photo/video folder (phone, camera, AI glasses).")
    ap.add_argument("--src", required=True, help="Local media folder containing photos/videos from any device.")
    ap.add_argument("--out-json", required=True, help="Output JSON path.")
    ap.add_argument("--out-js", default="", help="Optional output JS path (writes window.QUARK_DATA and window.REPORT_DATA).")
    ap.add_argument("--year", type=int, default=datetime.now().year, help="Report year (e.g. 2026).")
    ap.add_argument("--samples", type=int, default=220, help="Max photos to sample for color palette.")
    ap.add_argument("--device-label", default="", help="Optional display label (defaults to top EXIF model or '年度影像').")
    ap.add_argument("--filter-year", action="store_true", help="Keep only media whose resolved timestamp is in --year (recommended for multi-year phone archives).")
    ap.add_argument("--include-source-path", action="store_true", help="Write raw source_dir into JSON.")
    args = ap.parse_args()

    src = Path(args.src)
    if not src.exists():
        raise SystemExit(f"Source directory not found: {src}")

    data = build_data(src, args.year, args.samples, args.include_source_path, args.device_label, args.filter_year)
    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    out_json.write_text(payload, encoding="utf-8")

    if args.out_js:
        out_js = Path(args.out_js)
        out_js.parent.mkdir(parents=True, exist_ok=True)
        out_js.write_text(
            f"window.QUARK_DATA = {payload};\nwindow.REPORT_DATA = window.QUARK_DATA;\n",
            encoding="utf-8",
        )

    ov = data["overview"]
    meta = data["meta"]
    print(f"OK: {out_json}")
    print(
        f"CLEAN={data['dedup']['clean_total']} (photos={ov['photos']}, videos={ov['videos']}, "
        f"size={ov['total_gb']}GB, active_days={ov['active_days']})"
    )
    print(
        f"DEVICE={meta['device_label']} MODE={meta['hw_mode']} DT_SOURCES={meta['dt_sources']} "
        f"SEASONS={data['seasons']['ratios']} PEAK_HOUR={data['time']['peak_hour']}:00"
    )


if __name__ == "__main__":
    main()
