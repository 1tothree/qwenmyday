# Annual Report Mode（9:16 / 2:3 数据报告视频 + 7 页离线 H5）

`annual-report/` 是 `qwen-my-day` 的第二条独立管线，支持**手机、相机、AI 眼镜等任意设备**的纯本地照片/视频文件夹（自动三级时间解析：EXIF `DateTimeOriginal` → 文件名正则 → 文件 `mtime`；未传 `--device-label` 时自动读取主 EXIF 机型或回退「年度影像」），一键统计为：

1. **7 页离线 H5 年度报告**（统一主题色 × 杂志白，`1125×2436` 竖屏滑屏）
2. **HyperFrames 动效视频**（`30fps`，含手写描边封面片头 + 动态人格色 + BGM 断句渐弱对齐）：
   - `templates/hyperframes/`：`1080×1920`（`9:16` 竖屏）
   - `templates/hyperframes-2x3/`：`1080×1620`（`2:3` 竖屏，主流社媒标题/底栏遮挡最少）

> 与根目录 v1「我的一天」照片快剪完全独立、互不覆盖：
> - v1（`my-day`）：挑高分照片 → Node.js + FFmpeg → `1080×1620`（2:3）单日时间轴混剪。
> - v2（`annual-report`）：全量统计 → Python + HyperFrames + FFmpeg → `1080×1920`（9:16）或 `1080×1620`（2:3）年度数据报告视频 + H5。

## 环境要求

- **Python 3.10+** 及 `Pillow`（`pip install pillow`），用于颜色抽样与统计。
- **Node.js 18+** 及 `npx`，渲染固定使用 **`npx --yes hyperframes@0.10.75`**（避免最新版兼容性异常）。
- **FFmpeg / FFprobe** 需在系统 `PATH` 中（如缺失，先向用户确认安装路径，**不要盲扫全盘**）。

## 快速开始（4 步出片）

### 1. 生成统计数据（JSON + JS）

```bash
python annual-report/scripts/build_report_data.py \
  --src "<你的纯本地照片视频目录（手机/相机/眼镜通用）>" \
  --out-json annual-report/work/report_data.json \
  --out-js annual-report/work/assets/quark_data.js \
  --year 2026
```

### 2. （可选）生成 7 页离线 H5 报告

```bash
python annual-report/scripts/build_annual_html.py \
  --data annual-report/work/report_data.json \
  --out annual-report/work/annual_report_2026.html \
  --brand "#3B5BFF" \
  --slogan-line1 "100种瞬间" \
  --slogan-line2 "微笑在你的眼睛里" \
  --subtitle "—— 替换为你的副标题/引用出处"
```

### 3. 裁剪 BGM 并检测人声断句 + 渐入渐出

```bash
# 先探测指定区间内适合收尾的 RMS 静音谷点
python annual-report/scripts/trim_bgm_fade.py \
  --input "<你的BGM.mp3>" \
  --probe-start 55 --probe-end 95

# 按选定区间裁剪，并做 qsin 渐入渐出
python annual-report/scripts/trim_bgm_fade.py \
  --input "<你的BGM.mp3>" \
  --output annual-report/work/assets/bgm.mp3 \
  --start 55 --end 87.2 \
  --fade-in 0.8 --fade-out 2.2
```

### 4. 组装 HyperFrames 工程并渲染成片（`9:16` 或 `2:3`）

1. 按目标比例复制模板到工作目录（如 `work/video/`）：
   - `1080×1920`（9:16）：`annual-report/templates/hyperframes/`
   - `1080×1620`（2:3）：`annual-report/templates/hyperframes-2x3/`
2. 用第 1、3 步生成的 `quark_data.js`、`bgm.mp3` 替换对应文件。
3. 可选替换：
   - 封面底图：`assets/cover.jpg`（建议 `1200×1600` 亮底图/马赛克图）
   - 手写字体：`assets/fonts/handwriting.ttf`（参见 `templates/hyperframes/assets/fonts/README.md`）
   - 文案与主题：`assets/config.js`（参考 `config.example.js`）
4. （可选）按用户提供的 BGM 调整 8 幕卡点（见下节规范）。
5. 门禁检查与渲染（**每次大改递增版本号，防缓存混淆**）：

```bash
cd work/video
npx --yes hyperframes@0.10.75 check --json
npx --yes hyperframes@0.10.75 render --output out/annual_report_2x3_v1.mp4
```

## BGM 歌词 / 鼓点卡点规范（通用模板）

仓库模板保持中性均分节奏，不绑定任何具体歌名或秒数。实际制作时，Agent 应根据**用户提供的 BGM** 执行以下 4 步流程：

| 步骤 | 动作 | 通用判定 / 计算公式 | 安全边界与兜底 |
| :--- | :--- | :--- | :--- |
| **1. 定总长与尾点** | `trim_bgm_fade.py` 探测末尾断句 | 选高潮区间，在目标时长 **`28–36s`** 内取末尾 **RMS 静音谷点**截断 | 结尾必加 `qsin` 渐弱（`fade-out 2.0–2.5s`），避免半句腰斩 |
| **2. 找卡点锚点** | 听测 + `100ms` RMS 包络 | 找换气低谷后的首个爆发峰值：**`T1`** = 标题词起唱（入 `S01`）；**`T2`** = 下一句起唱（硬切 `S02`） | 纯音乐/无歌词时退化为均分节奏（`S00=3.0s`，后 7 幕均分） |
| **3. 分配 8 幕时长** | 锁死总长 `D`，摊匀剩余时间 | `S00 = T1`；`S01 = T2 - T1`；剩余 `R = D - T2` 按权重分给 `S02–S07`（图表幕略长、清单幕略短） | `S00` 建议 `2.5–4.0s`、`S01` `3.5–5.0s`、后 6 幕单幕 **`≥3.2s`** |
| **4. 同步时间轴** | 常量化写入 `index.html` | `<section>` 的 `data-start/duration` 与 JS 常量 `T1..T7` 一一对应，GSAP 全用 **`Ti + 相对偏移`** | 禁写死全局累加偏移；改动后必递增输出版本号（`v1→v2`） |

**执行约定**：
- **先提案、后渲染**：拿到新 BGM 后，先输出「新旧时段对照表 + 歌词/鼓点依据」，用户确认后再改 `index.html` 并渲染，避免盲渲返工。
- **起音 vs 重拍二选一**：`T2` 可取咬字起音（更贴“唱到即切”）或重拍峰值（通常晚 `0.2–0.3s`，更有打击感），由用户按听感拍板。
- **前奏过长兜底**：若主歌起唱超过 `4.5s`，优先裁剪音频头部，不硬拉长 `S00` 封面造成冷场。

## 全设备照片 / 视频格式与命名支持（v2.2）

`build_report_data.py` 按 **EXIF `DateTimeOriginal` → 文件名正则 → 文件 `mtime`** 三级优先级解析拍摄时间，跨年大相册可加 `--filter-year` 仅统计目标年份：

| 品牌 / 设备 | 常见命名格式 | 支持扩展名（自动忽略伴生文件） | 解析通道 |
| :--- | :--- | :--- | :--- |
| **Apple iPhone** | `IMG_XXXX.HEIC/JPG`、`2014-07-13 115631.jpg`、`2013_12_29_09_08_IMG_0342.JPG` | `.heic` / `.heif` / `.jpg` / `.png` / `.mov` / `.mp4`（跳过 `.aae`） | EXIF 优先（`.heic` 装 `pillow-heif` 可解）+ 正则 |
| **华为 Huawei** | `IMG_YYYYMMDD_HHMMSS.jpg`、`VID_...mp4`、`SVID_...mp4`（慢动作）、`1693440480648.png.jpg` | `.jpg` / `.heic` / `.mp4` | EXIF + 正则 + 13 位 Unix ms |
| **小米 / OPPO / vivo** | `IMG_YYYYMMDD_HHMMSS.jpg`、`VID_YYYYMMDD_HHMMSS.mp4`、纯时间戳 `YYYYMMDD_HHMMSS.jpg` | `.jpg` / `.heic` / `.dng` / `.mp4` | EXIF + 正则 |
| **Google Pixel / GCam** | `PXL_YYYYMMDD_HHMMSSxxx.jpg/.mp4` | `.jpg` / `.dng` / `.mp4` | EXIF + 正则 |
| **大疆 DJI** | `DJI_YYYYMMDDhhmmss_XXXX_D.MP4/MOV/DNG`、旧款 `DJI_XXXX.MP4/JPG` | `.jpg` / `.dng` / `.mp4` / `.mov`（**自动跳过 `.lrf` 预览与 `.srt` 字幕**） | 正则 / EXIF / `mtime` |
| **Insta360 / AI 眼镜 / 微信** | `PRO_VID_...`、`IMG_..._roll.jpg`、`微信图片_YYYYMMDDHHMMSS.jpg`、纯随机 `AIDA5624.JPG` | `.jpg` / `.mp4` / `.mkv`（跳过 `.trashed-*`、`(1)` 重复件、`.llc`） | EXIF + 紧凑 14 位正则 + `mtime` |
| **索尼 / 佳能 / 尼康 / 哈苏等相机** | `DSC01234` / `DSC_0001` / `IMG_1234` / `_MG_1234` / 自定义前缀（如 `JYK00002.JPG`） | `.arw`/`.srf`/`.sr2`（索尼）、`.cr3`/`.cr2`/`.crw`（佳能）、`.nef`/`.nrw`（尼康）、`.3fr`/`.fff`（哈苏）、`.raf`/`.rw2`/`.orf`/`.dng`/`.hif`、`.mts`/`.m2ts`（自动跳过 `.xmp`/`.xml`） | EXIF 优先（如 `TIFF/IFD` 可读）→ `mtime`；色卡抽样优先光栅图 |

## 隐私与脱敏原则

公开仓库中**不包含**任何个人数据：
- 不提交真实统计 JSON/JS、个人照片、马赛克封面图、私人手写 `.ttf`、版权 `.mp3` 或渲染成片 `.mp4`。
- 以上文件均已在仓库根目录 `.gitignore` 中忽略。
- `build_report_data.py` 默认跳过 `.trashed-*` 及 `(1)` 重复副本，仅做逻辑去重，**绝不修改或删除原素材**。

## 常见问题（避坑清单）

- **页脚/文字被底边裁切**：先运行 `hyperframes check --json`，确保主容器 `overflow: hidden` 且 `.foot` 设置 `flex-shrink: 0`，内页 `inner` 保持合理上下内边距。
- **字体告警 `font_family_without_font_face`**：模板默认使用系统无衬线 `Noto Sans SC` / `Outfit` / `Montserrat` 兜底；手写字体缺失时自动回退无衬线体。
- **视频核验防上下文爆炸**：不要将批量抽帧直接粘贴进主对话窗；先跑文本门禁，再委托轻量视觉子代理返回纯文本问题清单。
