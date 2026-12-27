# Annual Report Mode（9:16 数据报告视频 + 7 页离线 H5）

`annual-report/` 是 `qwen-my-day` v2.0 新增的第二条独立管线，用于把**纯本地**智能眼镜照片/视频文件夹统计为：

1. **7 页离线 H5 年度报告**（统一主题色 × 杂志白，`1125×2436` 竖屏滑屏）
2. **9:16 竖屏 HyperFrames 动效视频**（`1080×1920`, `30fps`，含手写描边封面片头 + 动态人格色 + BGM 断句渐弱对齐）

> 与根目录 v1「我的一天」照片快剪完全独立、互不覆盖：
> - v1（`my-day`）：挑高分照片 → Node.js + FFmpeg → `1080×1620`（2:3）单日时间轴混剪。
> - v2（`annual-report`）：全量统计 → Python + HyperFrames + FFmpeg → `1080×1920`（9:16）年度数据报告视频 + H5。

## 环境要求

- **Python 3.10+** 及 `Pillow`（`pip install pillow`），用于颜色抽样与统计。
- **Node.js 18+** 及 `npx`，渲染固定使用 **`npx --yes hyperframes@0.10.75`**（避免最新版兼容性异常）。
- **FFmpeg / FFprobe** 需在系统 `PATH` 中（如缺失，先向用户确认安装路径，**不要盲扫全盘**）。

## 快速开始（4 步出片）

### 1. 生成统计数据（JSON + JS）

```bash
python annual-report/scripts/build_report_data.py \
  --src "<你的纯本地眼镜照片视频目录>" \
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

### 4. 组装 HyperFrames 工程并渲染 9:16 成片

1. 将 `annual-report/templates/hyperframes/` 复制到你的工作目录（如 `work/video/`）。
2. 用第 1、3 步生成的 `quark_data.js`、`bgm.mp3` 替换对应文件。
3. 可选替换：
   - 封面底图：`assets/cover.jpg`（建议 `1200×1600` 亮底图/马赛克图）
   - 手写字体：`assets/fonts/handwriting.ttf`（参见 `templates/hyperframes/assets/fonts/README.md`）
   - 文案与主题：`assets/config.js`（参考 `config.example.js`）
4. 门禁检查与渲染（**每次大改递增版本号，防缓存混淆**）：

```bash
cd work/video
npx --yes hyperframes@0.10.75 check --json
npx --yes hyperframes@0.10.75 render --output out/annual_report_9x16_v1.mp4
```

## 隐私与脱敏原则

公开仓库中**不包含**任何个人数据：
- 不提交真实统计 JSON/JS、个人照片、马赛克封面图、私人手写 `.ttf`、版权 `.mp3` 或渲染成片 `.mp4`。
- 以上文件均已在仓库根目录 `.gitignore` 中忽略。
- `build_report_data.py` 默认跳过 `.trashed-*` 及 `(1)` 重复副本，仅做逻辑去重，**绝不修改或删除原素材**。

## 常见问题（避坑清单）

- **页脚/文字被底边裁切**：先运行 `hyperframes check --json`，确保主容器 `overflow: hidden` 且 `.foot` 设置 `flex-shrink: 0`，内页 `inner` 保持合理上下内边距。
- **字体告警 `font_family_without_font_face`**：模板默认使用系统无衬线 `Noto Sans SC` / `Outfit` / `Montserrat` 兜底；手写字体缺失时自动回退无衬线体。
- **视频核验防上下文爆炸**：不要将批量抽帧直接粘贴进主对话窗；先跑文本门禁，再委托轻量视觉子代理返回纯文本问题清单。
