#!/usr/bin/env python3
"""End-to-end smoke test using synthetic JPEGs with EXIF metadata."""

import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "rainbow_9grid.py"

ANCHOR_RGB = [
    (25, 65, 165), (70, 150, 220), (35, 175, 155), (45, 175, 105), (140, 200, 45),
    (230, 185, 35), (235, 205, 55), (235, 125, 40), (210, 55, 45),
]


def make_photo(path, base_rgb, dt, idx=0):
    rng = np.random.default_rng(1000 + idx)
    h, w = 760, 980
    y, x = np.mgrid[0:h, 0:w]
    angle = (idx * 0.85)
    shade = 0.72 + 0.35 * (np.cos(angle) * (x / w - 0.5) + np.sin(angle) * (y / h - 0.5))
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[..., c] = base_rgb[c] * shade
    # Place distinct geometric accents per image so perceptual dHash treats them as unique scenes.
    cx = w * (0.20 + 0.60 * ((idx * 37) % 11) / 10.0)
    cy = h * (0.20 + 0.60 * ((idx * 53) % 11) / 10.0)
    rad = min(w, h) * (0.12 + 0.08 * (idx % 4))
    accent = ((x - cx) ** 2 + (y - cy) ** 2) < rad ** 2
    arr[accent] = np.clip(np.array(base_rgb) * 1.18 + 25, 0, 255)
    stripe = ((x * (idx % 3 + 1) + y * ((idx + 1) % 3 + 1)) % 140) < 35
    arr[stripe] = np.clip(arr[stripe] * 0.86, 0, 255)
    arr += rng.normal(0, 5.0, arr.shape)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    exif = Image.Exif()
    exif[36867] = dt.strftime("%Y:%m:%d %H:%M:%S")
    exif[306] = dt.strftime("%Y:%m:%d %H:%M:%S")
    img.save(path, format="JPEG", quality=92, exif=exif)


def assert_jpeg(path):
    assert path.exists(), f"Missing output: {path}"
    with Image.open(path) as im:
        assert im.size == (1800, 1800), f"{path.name} size is {im.size}, expected (1800, 1800)"
        assert len(im.getexif()) == 0, f"{path.name} unexpectedly contains EXIF metadata"


def main():
    with tempfile.TemporaryDirectory(prefix="rainbow_9grid_test_") as tmp:
        tmp_dir = Path(tmp)
        photos = tmp_dir / "photos"
        photos.mkdir()
        out_dir = tmp_dir / "output"
        start = datetime(2025, 1, 1, 8, 0, 0)
        for i in range(36):
            dt = start + timedelta(days=i * 10, hours=i)
            color = ANCHOR_RGB[i % 9]
            make_photo(photos / f"photo_{i:03d}.jpg", color, dt, idx=i)

        for mode in ("tile", "continuous"):
            mode_dir = out_dir / mode
            cmd = [sys.executable, str(SCRIPT), "run", "--input", str(photos),
                   "--out-dir", str(mode_dir), "--size", "1800", "--mode", mode]
            subprocess.run(cmd, check=True, cwd=ROOT)
            for idx in range(1, 10):
                assert_jpeg(mode_dir / f"{idx:02d}.jpg")
            assert_jpeg(mode_dir / "preview_9grid.jpg")

    print("Smoke test passed: 01.jpg-09.jpg and preview_9grid.jpg are 1800x1800 with no EXIF.")


if __name__ == "__main__":
    main()
