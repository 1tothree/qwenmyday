# -*- coding: utf-8 -*-
"""Probe quiet vocal gaps via FFmpeg RMS and trim BGM with smooth qsin fade-in/out."""
import argparse
import re
import shutil
import subprocess
from pathlib import Path

RE_TIME = re.compile(r"pts_time:([0-9.]+)")
RE_RMS = re.compile(r"lavfi\.astats\.Overall\.RMS_level=([-inf0-9.]+)")


def require_ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise SystemExit("ffmpeg not found in PATH. Install FFmpeg or add its bin directory to PATH.")
    return ff


def probe_gaps(ffmpeg: str, audio: Path, start: float, end: float, threshold_db: float = -20.0):
    duration = max(0.5, end - start)
    cmd = [
        ffmpeg, "-hide_banner", "-nostats",
        "-ss", f"{start:.3f}", "-t", f"{duration:.3f}",
        "-i", str(audio),
        "-af", "asetnsamples=n=4410:p=0,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    cur_t = None
    points = []
    for line in (proc.stderr + "\n" + proc.stdout).splitlines():
        mt = RE_TIME.search(line)
        if mt:
            cur_t = float(mt.group(1))
        mr = RE_RMS.search(line)
        if mr and cur_t is not None:
            val_s = mr.group(1)
            rms = -99.0 if "inf" in val_s else float(val_s)
            points.append((start + cur_t, rms))

    gaps = []
    for i in range(1, len(points)):
        t_prev, r_prev = points[i - 1]
        t_cur, r_cur = points[i]
        if r_prev <= threshold_db and r_cur > threshold_db + 6.0:
            gaps.append((t_prev, r_prev, r_cur))

    print(f"Probed {start:.2f}s ~ {end:.2f}s ({len(points)} windows, threshold={threshold_db} dB):")
    if not gaps:
        print("  No sharp quiet->vocal transitions found. Try adjusting --threshold-db.")
        return
    for t_g, r_before, r_after in gaps[:20]:
        print(f"  gap around {t_g:.2f}s (rms {r_before:.1f} dB -> {r_after:.1f} dB)")


def trim_and_fade(ffmpeg: str, audio: Path, output: Path, start: float, end: float, fade_in: float, fade_out: float):
    duration = end - start
    if duration <= 0.5:
        raise SystemExit("Invalid clip range: --end must be greater than --start by at least 0.5s.")
    fade_out_start = max(0.0, duration - fade_out)
    af = (
        f"afade=t=in:st=0:d={fade_in:.3f}:curve=qsin,"
        f"afade=t=out:st={fade_out_start:.3f}:d={fade_out:.3f}:curve=qsin"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{start:.3f}", "-t", f"{duration:.3f}",
        "-i", str(audio),
        "-af", af,
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(output),
    ]
    subprocess.run(cmd, check=True)
    print(f"OK: {output} ({duration:.2f}s, fade_in={fade_in:.2f}s, fade_out={fade_out:.2f}s)")


def main():
    ap = argparse.ArgumentParser(description="Trim BGM with quiet-gap probe and qsin fade-in/out.")
    ap.add_argument("--input", required=True, help="Input audio file path (MP3/WAV/M4A).")
    ap.add_argument("--output", default="", help="Output trimmed MP3 path.")
    ap.add_argument("--start", type=float, default=0.0, help="Trim start time in seconds.")
    ap.add_argument("--end", type=float, default=0.0, help="Trim end time in seconds.")
    ap.add_argument("--fade-in", type=float, default=0.8, help="Fade-in seconds.")
    ap.add_argument("--fade-out", type=float, default=2.2, help="Fade-out seconds.")
    ap.add_argument("--probe-start", type=float, default=None, help="Probe quiet gaps starting at (sec).")
    ap.add_argument("--probe-end", type=float, default=None, help="Probe quiet gaps ending at (sec).")
    ap.add_argument("--threshold-db", type=float, default=-20.0, help="Silence threshold in dB for probing.")
    args = ap.parse_args()

    ffmpeg = require_ffmpeg()
    src = Path(args.input)
    if not src.exists():
        raise SystemExit(f"Input audio not found: {src}")

    if args.probe_start is not None and args.probe_end is not None:
        probe_gaps(ffmpeg, src, args.probe_start, args.probe_end, args.threshold_db)
        if not args.output:
            return

    if not args.output or args.end <= args.start:
        raise SystemExit("Provide --output, --start, and --end (or use --probe-start / --probe-end).")
    trim_and_fade(ffmpeg, src, Path(args.output), args.start, args.end, args.fade_in, args.fade_out)


if __name__ == "__main__":
    main()
