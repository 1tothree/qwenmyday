# Rainbow 9-Grid / 彩虹九宫格相册工具

A clean, local-only CLI that curates, color-harmonizes, and renders nine cohesive square photo collages plus a 3×3 overview.
一款纯本地运行的命令行工具，自动筛选、按色相编排并渲染九张协调的方形拼图及一张 3×3 总览图。

## Features / 特性亮点

- **9-anchor color arc**: deep blue (225°) through cyan, green, gold, orange to warm red (3°), ordered strictly `01`–`09`.
  **九色锚点色环**：从深蓝 (225°) 到暖红 (3°)，输出始终严格按 `01`–`09` 排列。
- **Smart curation**: EXIF orientation & optional year filtering, screenshot/document heuristics, aspect-ratio filtering, and perceptual dHash deduplication.
  **智能筛选**：EXIF 方向校正与年份过滤、截图/文档识别、极端长宽比过滤及 dHash 感知去重。
- **Balanced selection**: scarcity-first allocation with per-hour/per-month diversity caps, Lab warm-direction ordering, and review sheet export.
  **均衡编排**：稀缺色优先分配、每小时/每月数量上限、Lab 暖色投影排序与选片审阅图。
- **Subject-aware rendering & grading**: sliding-window crop protection and three grading modes (`none` / `gentle` / `stylized`), borderless full-bleed layout, and stripped EXIF on outputs.
  **护主体裁切与调色**：滑窗构图保护、三档调色模式、无外框满铺画布，输出图片不写入 EXIF。
- **Minimal dependencies**: Python standard library + Pillow + NumPy only.
  **轻量依赖**：仅使用 Python 标准库、Pillow 与 NumPy。

## Installation / 安装

Requires Python 3.10+.

```bash
pip install pillow numpy
```

## Usage / 命令行用法

```bash
# 1. Analyze photos and save quality/color metadata
python rainbow_9grid.py analyze --input ./photos --out ./work/analysis.json --min-side 600

# 2. Select photos into the 9 hue blocks (with optional review grid and blacklist)
python rainbow_9grid.py select --analysis ./work/analysis.json --out ./work/selection.json --review ./work/review.jpg --grid auto

# 3. Render 01.jpg..09.jpg and preview_9grid.jpg
python rainbow_9grid.py render --selection ./work/selection.json --out-dir ./output --size 1800 --gap 1 --enhance stylized --preview preview_9grid.jpg

# 4. One-step pipeline: analyze -> select -> render
python rainbow_9grid.py run --input ./photos --out-dir ./output --grid auto --size 1800 --enhance stylized
# 5. Seamless full-canvas diagonal gradient (V5 continuous mode)
python rainbow_9grid.py run --input ./photos --out-dir ./output --grid auto --size 1800 --enhance stylized --mode continuous
```

Optional flags:
- `--year YYYY`: keep photos from a specific year (`analyze` / `run`).
- `--blacklist FILE`: text file with paths or substrings to exclude (`select` / `run`).
- `--grid auto|2x2|3x3|3x4|4x4`: cells per collage; `auto` picks `4x4` (≥180 photos), `3x4` (≥120), `3x3` (≥81), otherwise `2x2`.
- `--mode tile|continuous`: `tile` (default) uses 9 discrete hue blocks (V4); `continuous` applies a seamless diagonal pixel-level gradient across the full 3×3 canvas (V5).

## Enhancement Modes / 调色模式

- **`none`**: No color grading; only crop and resize. 不调整颜色，仅做裁切与缩放。
- **`gentle`**: Shadow lift (+0.09), slight contrast (1.06), and +22% natural saturation with zero hue shift. 轻提阴影、微对比 1.06、自然饱和度 +22%，零色相偏移。
- **`stylized` (default)**: Shadow lift, micro-contrast (1.07), Gaussian hue-affinity pull toward each block's anchor color, selective saturation boost/restraint, and a midtone soft-light veil that preserves highlights and shadow detail. 默认模式：阴影轻提、微对比 1.07、高斯色相亲和牵引本位色、自然饱和度调整、压低无关杂色，并以中间调柔光色罩统一色调，同时保留纯白高光与暗部层次。

## Privacy / 隐私声明

All processing runs locally on your machine. No photos, metadata, or analytics are uploaded. Output JPEGs are written without EXIF metadata to avoid leaking location or device information; keep the generated `analysis.json` and `selection.json` private if sharing output folders, as they record source file paths.

所有处理均在本地完成，不会上传任何照片或元数据。输出的 JPEG 均不携带 EXIF 信息，避免泄露拍摄位置或设备信息。`analysis.json` 与 `selection.json` 记录了源文件路径，如需分享输出目录请注意移除。

## License / 开源协议

MIT License.
