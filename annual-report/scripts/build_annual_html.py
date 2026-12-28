# -*- coding: utf-8 -*-
import json
from pathlib import Path

import argparse
BASE = Path(".")
DATA_JSON = BASE / "report_data.json"
OUT_HTML = BASE / "annual_report_2026.html"

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>2026 年度影像报告</title>
<style>
  :root {
    --brand: #3B5BFF;        /* 千问标志蓝 · 改这里一键换全篇主色 */
    --brand-soft: #6D87FF;
    --brand-deep: #243FCC;
    --brand-tint: #EEF2FF;
    --bg: #F7F8FC;
    --card: #FFFFFF;
    --border: #E4E9F7;
    --ink: #121826;
    --muted: #5E677D;
    --faint: #8F98AD;
    --font-sans: "HarmonyOS Sans SC", "MiSans", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", Helvetica, Arial, sans-serif;
    --font-num: "Outfit", "DIN Alternate", "Bahnschrift", "PingFang SC", sans-serif;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: #EAEEF7;
    color: var(--ink);
    font-family: var(--font-sans);
    -webkit-font-smoothing: antialiased;
    user-select: none;
  }
  body {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    padding: 12px 10px;
    background:
      radial-gradient(circle at 18% 12%, rgba(59,91,255,0.10), transparent 45%),
      radial-gradient(circle at 86% 88%, rgba(109,135,255,0.09), transparent 45%),
      #EAEEF7;
  }

  /* 顶部极简导航条 */
  .top-nav {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;
    gap: 6px;
    z-index: 50;
  }
  .nav-pill {
    appearance: none;
    border: 1px solid #D7DDF0;
    background: rgba(255,255,255,0.82);
    color: var(--muted);
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
    white-space: nowrap;
  }
  .nav-pill:hover { border-color: var(--brand-soft); color: var(--brand); background: #fff; }
  .nav-pill.active {
    background: var(--brand);
    color: #fff;
    border-color: var(--brand);
    box-shadow: 0 4px 14px rgba(59,91,255,0.28);
  }

  .stage-shell {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 18px;
    width: 100%;
    flex: 1;
    min-height: 0;
  }

  /* 1125 x 2436 标准小红书/年度报告竖屏画布 */
  .phone {
    position: relative;
    height: min(calc(100vh - 82px), 840px);
    aspect-ratio: 1125 / 2436;
    max-width: 94vw;
    border-radius: 30px;
    overflow: hidden;
    background: var(--bg);
    box-shadow:
      0 26px 70px rgba(24, 39, 94, 0.16),
      0 0 0 1px rgba(255,255,255,0.9);
    container-type: inline-size;
    touch-action: none;
  }

  .slides {
    width: 100%;
    height: 100%;
    transition: transform 0.66s cubic-bezier(0.22, 1, 0.36, 1);
    will-change: transform;
  }

  /* 统一杂志白母版底色（所有页共用一套视觉语言） */
  .slide {
    position: relative;
    width: 100%;
    height: 100%;
    overflow: hidden;
    background:
      radial-gradient(ellipse 88% 36% at 14% 4%, rgba(59,91,255,0.095) 0%, rgba(59,91,255,0) 68%),
      radial-gradient(ellipse 75% 32% at 92% 96%, rgba(109,135,255,0.085) 0%, rgba(109,135,255,0) 70%),
      var(--bg);
    color: var(--ink);
  }

  /* 轻柔纸感颗粒 */
  .noise {
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 20;
    mix-blend-mode: multiply;
    opacity: 0.045;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.88' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
    background-size: 220px 220px;
  }

  .page-inner {
    position: relative;
    z-index: 5;
    width: 100%;
    height: 100%;
    padding: 9.8% 7.4% 6.8%;
    display: flex;
    flex-direction: column;
    gap: 2.2cqi;
  }

  /* 统一页眉：千问蓝眉标 + 墨黑标题 */
  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 1.5cqi;
    align-self: flex-start;
    font-size: 2.95cqi;
    letter-spacing: 0.12em;
    font-weight: 700;
    color: var(--brand);
    text-transform: uppercase;
  }
  .eyebrow::before {
    content: "";
    width: 1.8cqi;
    height: 1.8cqi;
    border-radius: 50%;
    background: var(--brand);
  }
  .p-title {
    margin-top: 1.4cqi;
    font-size: 7.2cqi;
    line-height: 1.26;
    font-weight: 900;
    color: var(--ink);
    letter-spacing: -0.025em;
    word-break: keep-all;
  }
  .page-head {
    min-height: 30cqi;
    display: flex;
    flex-direction: column;
    flex-shrink: 0;
  }
  .p-title .hl { color: var(--brand); }
  .p-sub {
    margin-top: 1cqi;
    font-size: 3.65cqi;
    line-height: 1.5;
    color: var(--muted);
  }
  .p-sub b { color: var(--brand); font-weight: 700; }

  .num { font-family: var(--font-num); font-variant-numeric: tabular-nums; }

  /* 统一白底杂志卡片 */
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 4cqi;
    box-shadow: 0 8px 24px rgba(36, 63, 204, 0.05);
  }

  /* 统一页脚与细蓝进度条 */
  .pg-foot {
    margin-top: auto;
    padding-top: 3cqi;
    display: flex;
    flex-direction: column;
    gap: 1.8cqi;
  }
  .progress-track {
    width: 100%;
    height: 0.7cqi;
    border-radius: 99px;
    background: #E4E9F7;
    overflow: hidden;
  }
  .progress-bar {
    height: 100%;
    border-radius: 99px;
    background: linear-gradient(90deg, var(--brand-soft), var(--brand));
  }
  .foot-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 2.55cqi;
    color: var(--faint);
    font-weight: 600;
    letter-spacing: 0.04em;
  }
  .foot-row .pg-no { color: var(--brand); font-family: var(--font-num); font-weight: 700; }

  /* 侧边翻页按钮与圆点 */
  .side-controls {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }
  .arrow-btn {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    border: 1px solid #D7DDF0;
    background: #fff;
    color: var(--brand);
    font-size: 14px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 4px 12px rgba(36,63,204,0.08);
    transition: all 0.2s ease;
  }
  .arrow-btn:hover:not(:disabled) { background: var(--brand-tint); }
  .arrow-btn:disabled { opacity: 0.3; cursor: not-allowed; }
  .dots { display: flex; flex-direction: column; gap: 7px; padding: 6px 0; }
  .dot-i {
    width: 7px;
    height: 7px;
    border-radius: 99px;
    background: #C9D2EC;
    border: none;
    cursor: pointer;
    transition: all 0.25s ease;
  }
  .dot-i.active { height: 22px; background: var(--brand); }

  /* ============ P01 年度总览 ============ */
  .hero-stat {
    margin-top: auto;
    padding: 8cqi 5.4cqi;
    border-radius: 5cqi;
    background: linear-gradient(145deg, #FFFFFF 0%, #F2F5FF 100%);
    border: 1px solid #DCE3F9;
    box-shadow: 0 14px 36px rgba(59,91,255,0.08);
  }
  .hero-num-big {
    font-size: 22cqi;
    line-height: 0.96;
    font-weight: 800;
    color: var(--brand);
    letter-spacing: -0.04em;
  }
  .hero-unit {
    margin-top: 2.4cqi;
    font-size: 3.9cqi;
    color: var(--muted);
    font-weight: 600;
  }
  .ov-grid {
    margin-top: 2.8cqi;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 3.4cqi;
  }
  .ov-card { padding: 5.6cqi 4.2cqi; }
  .ov-card .k { font-size: 3.1cqi; color: var(--faint); font-weight: 600; }
  .ov-card .v { font-size: 8.8cqi; font-weight: 800; margin-top: 1.2cqi; color: var(--ink); }
  .ov-card .d { font-size: 2.85cqi; color: var(--brand); margin-top: 0.9cqi; font-weight: 600; }
  .note-pill {
    margin-top: 2.4cqi;
    margin-bottom: auto;
    padding: 4.2cqi 4.4cqi;
    border-radius: 3.6cqi;
    background: var(--brand-tint);
    border: 1px solid #D9E2FF;
    font-size: 3.15cqi;
    line-height: 1.65;
    color: #2B3B6E;
  }
  .note-pill b { color: var(--brand-deep); }

  /* ============ P02 四季拍照占比（柔和低饱和四色嵌卡） ============ */
  .sz-frame {
    position: relative;
    margin-top: 4cqi;
    flex: 1;
    border-radius: 4.6cqi;
    overflow: hidden;
    border: 1px solid var(--border);
    box-shadow: 0 12px 32px rgba(36,63,204,0.08);
  }
  .sz-blk { position: absolute; overflow: hidden; }
  /* 降饱和柔和 Pastel 版，既保留网易云四季辨识度又贴合杂志白母版 */
  .sz-blk[data-s="spring"] { background: linear-gradient(180deg, #D5F1FA 0%, #CFF6EC 52%, #D7F0C2 100%); }
  .sz-blk[data-s="summer"] { background: linear-gradient(180deg, #FCE4D7 0%, #F2D7F0 42%, #FCD3DF 100%); }
  .sz-blk[data-s="autumn"] { background: linear-gradient(180deg, #D8E0FD 0%, #FBE2C6 52%, #F9C3AE 100%); }
  .sz-blk[data-s="winter"] { background: linear-gradient(180deg, #DEE5FD 0%, #C7E1FA 52%, #DFD6FB 100%); }
  .sz-txt { position: absolute; z-index: 12; display: flex; flex-direction: column; }
  .sz-txt.left { left: 6.4%; align-items: flex-start; text-align: left; }
  .sz-txt.right { right: 6.4%; align-items: flex-end; text-align: right; }
  .sz-ch { font-size: 8cqi; font-weight: 900; line-height: 1.05; }
  .sz-pct { font-family: var(--font-num); font-size: 10.2cqi; font-weight: 800; color: var(--ink); line-height: 1.08; }
  .sz-tag { font-size: 3.3cqi; color: rgba(18,24,38,0.82); font-weight: 600; margin-top: 0.5cqi; white-space: nowrap; }
  .sz-sub { font-size: 2.75cqi; color: rgba(18,24,38,0.58); font-weight: 600; margin-top: 0.35cqi; white-space: nowrap; }
  #seasonDots { position: absolute; inset: 0; width: 100%; height: 100%; z-index: 8; pointer-events: none; }
  .sz-fig { position: absolute; right: 5.5%; width: 15.5cqi; height: 15.5cqi; z-index: 10; pointer-events: none; animation: fFloat 4.2s ease-in-out infinite; }
  @keyframes fFloat { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-2.5%); } }

  /* ============ P03 最爱拍照时间（千问蓝 24h 刻度盘） ============ */
  .tm-hero-row {
    margin-top: 2cqi;
    display: flex;
    align-items: baseline;
    gap: 2.4cqi;
  }
  .tm-hero-row .word { font-size: 11.8cqi; font-weight: 900; color: var(--brand); line-height: 1; }
  .tm-hero-row .rng { font-family: var(--font-num); font-size: 5.8cqi; font-weight: 800; color: var(--ink); }
  .tm-card {
    margin-top: auto;
    padding: 4.8cqi 4cqi;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .tm-dial-wrap { position: relative; width: 70cqi; height: 70cqi; display: flex; align-items: center; justify-content: center; }
  .tm-dial-wrap svg { width: 100%; height: 100%; }
  .tm-center { position: absolute; text-align: center; }
  .tm-center .t1 { font-size: 2.8cqi; color: var(--faint); font-weight: 600; }
  .tm-center .t2 { font-family: var(--font-num); font-size: 11cqi; font-weight: 800; color: var(--ink); line-height: 1.04; }
  .tm-center .t3 { font-size: 3.3cqi; color: var(--brand); font-weight: 700; margin-top: 0.5cqi; }
  .p6-card { margin-top: 2cqi; margin-bottom: auto; padding: 4.8cqi 4.4cqi; display: flex; flex-direction: column; gap: 3.2cqi; }
  .p6-row { display: grid; grid-template-columns: 11cqi 1fr 13cqi; align-items: center; gap: 2.4cqi; font-size: 3.45cqi; }
  .p6-lbl { font-weight: 700; color: var(--muted); }
  .p6-row.top .p6-lbl { color: var(--brand); font-weight: 900; }
  .p6-trk { height: 2.8cqi; border-radius: 99px; background: #ECEFF8; overflow: hidden; }
  .p6-fill { height: 100%; border-radius: 99px; background: #9FB2FF; }
  .p6-row.top .p6-fill { background: linear-gradient(90deg, var(--brand-soft), var(--brand)); }
  .p6-val { text-align: right; font-family: var(--font-num); font-weight: 700; color: var(--muted); }
  .p6-row.top .p6-val { color: var(--ink); font-weight: 800; }

  /* ============ P04 365天热力年历 + 月度脉冲 ============ */
  .cal-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.6cqi; margin-top: auto; }
  .cal-box { padding: 4.2cqi 2.2cqi; text-align: center; }
  .cal-box .v { font-family: var(--font-num); font-size: 7.4cqi; font-weight: 800; color: var(--brand); }
  .cal-box .k { font-size: 2.75cqi; color: var(--muted); margin-top: 0.7cqi; font-weight: 600; }
  .heatmap-card { margin-top: 2cqi; padding: 4.8cqi 4cqi; }
  .hm-head { display: flex; justify-content: space-between; font-size: 3cqi; font-weight: 700; color: var(--ink); margin-bottom: 2.8cqi; }
  .hm-head span:last-child { color: var(--brand); font-weight: 600; }
  .hm-grid { display: grid; grid-template-columns: repeat(26, 1fr); gap: 0.75cqi; }
  .hm-cell { aspect-ratio: 1; border-radius: 0.6cqi; background: #EFF2FA; }
  .hm-l1 { background: #C8D4FF; }
  .hm-l2 { background: #8DA5FF; }
  .hm-l3 { background: #5673FF; }
  .hm-l4 { background: #2642D6; }
  .month-card { margin-top: 2cqi; padding: 4.6cqi 3.6cqi 3.6cqi; }
  .m-bars { display: grid; grid-template-columns: repeat(12, 1fr); gap: 1.5cqi; height: 34cqi; align-items: end; margin-top: 2.6cqi; }
  .m-col { display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; gap: 1cqi; }
  .m-bar { width: 100%; border-radius: 1.2cqi 1.2cqi 0.5cqi 0.5cqi; background: #B8C7FF; min-height: 1cqi; }
  .m-bar.peak { background: linear-gradient(180deg, var(--brand-soft), var(--brand)); }
  .m-lbl { font-size: 2.2cqi; color: var(--faint); font-weight: 600; }

  /* ============ P05 深夜与节日时刻 ============ */
  .night-hero { margin-top: auto; padding: 6cqi 4.8cqi; }
  .nh-top { display: flex; align-items: baseline; gap: 2.6cqi; }
  .nh-big { font-family: var(--font-num); font-size: 14cqi; font-weight: 800; color: var(--brand); line-height: 1; }
  .nh-label { font-size: 3.5cqi; color: var(--muted); font-weight: 600; }
  .nh-row {
    display: flex;
    justify-content: space-between;
    margin-top: 3.4cqi;
    padding-top: 3.2cqi;
    border-top: 1px solid #EEF1F8;
    font-size: 3.35cqi;
    color: var(--muted);
  }
  .nh-row b { color: var(--ink); font-weight: 800; }
  .fest-title { margin-top: 3.8cqi; font-size: 3.85cqi; font-weight: 800; color: var(--ink); }
  .fest-list { margin-top: 1.6cqi; margin-bottom: auto; display: flex; flex-direction: column; gap: 2.8cqi; }
  .fest-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4cqi 4.2cqi;
  }
  .fest-item .fn { font-size: 3.7cqi; font-weight: 700; color: var(--ink); }
  .fest-item .fd { font-size: 2.8cqi; color: var(--faint); margin-top: 0.4cqi; }
  .fest-item .fc {
    font-family: var(--font-num);
    font-size: 4.2cqi;
    font-weight: 800;
    color: var(--brand);
    background: var(--brand-tint);
    padding: 1.2cqi 3cqi;
    border-radius: 99px;
  }

  /* ============ P06 年度色彩光谱 & 第一视角彩蛋 ============ */
  .color-card { margin-top: auto; padding: 5cqi 4.2cqi; }
  .hue-strip { height: 11.5cqi; border-radius: 2.8cqi; overflow: hidden; display: flex; }
  .hue-seg { height: 100%; }
  .hue-top {
    margin-top: 3.8cqi;
    display: flex;
    align-items: center;
    gap: 3.2cqi;
    padding-top: 3.4cqi;
    border-top: 1px solid #EEF1F8;
  }
  .hue-dot { width: 11.5cqi; height: 11.5cqi; border-radius: 50%; flex-shrink: 0; border: 2px solid #fff; box-shadow: 0 4px 14px rgba(0,0,0,0.12); }
  .pal-row { display: grid; grid-template-columns: repeat(8, 1fr); gap: 1.4cqi; margin-top: 3.4cqi; }
  .pal-chip { height: 7.8cqi; border-radius: 1.8cqi; border: 1px solid rgba(18,24,38,0.08); }
  .hw-title { margin-top: 3.6cqi; font-size: 3.85cqi; font-weight: 800; color: var(--ink); }
  .hw-grid { margin-top: 1.6cqi; display: grid; grid-template-columns: 1fr 1fr; gap: 3cqi; }
  .hw-box { padding: 4.8cqi 3.8cqi; }
  .hw-box .v { font-family: var(--font-num); font-size: 7.6cqi; font-weight: 800; color: var(--brand); }
  .hw-box .k { font-size: 2.95cqi; color: var(--muted); margin-top: 0.8cqi; font-weight: 600; }
  .scene-slot {
    margin-top: 2cqi;
    margin-bottom: auto;
    padding: 3.4cqi 3.8cqi;
    border-radius: 3.2cqi;
    border: 1px dashed #B9C6F2;
    background: var(--brand-tint);
    font-size: 2.85cqi;
    color: #3C4D82;
    line-height: 1.55;
  }

  /* ============ P07 拍照人格终章海报（动态主题色，不再写死蓝色） ============ */
  .poster-card {
    margin-top: auto;
    padding: 8cqi 5.4cqi;
    border-radius: 5.2cqi;
    background: var(--persona-bg, linear-gradient(145deg, #3B5BFF 0%, #5270FF 55%, #6B86FF 100%));
    color: #fff;
    box-shadow: 0 18px 44px var(--persona-shadow, rgba(59,91,255,0.28));
  }
  .persona-badge {
    display: inline-block;
    padding: 1.4cqi 3.6cqi;
    border-radius: 99px;
    background: rgba(255,255,255,0.18);
    border: 1px solid rgba(255,255,255,0.3);
    font-size: 2.85cqi;
    font-weight: 700;
    letter-spacing: 0.08em;
  }
  .persona-name {
    margin-top: 4.4cqi;
    font-size: 7.2cqi;
    line-height: 1.16;
    font-weight: 900;
    letter-spacing: -0.02em;
    white-space: nowrap;
  }
  .tags-wrap { display: flex; flex-wrap: wrap; gap: 2.2cqi; margin-top: 5cqi; }
  .tag-chip {
    padding: 1.7cqi 3.4cqi;
    border-radius: 99px;
    background: rgba(255,255,255,0.16);
    border: 1px solid rgba(255,255,255,0.24);
    font-size: 3.1cqi;
    font-weight: 600;
  }
  .poster-stats {
    margin-top: 3cqi;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 3cqi;
  }
  .ps-item { padding: 4.8cqi 4cqi; }
  .ps-item .v { font-family: var(--font-num); font-size: 7.4cqi; font-weight: 800; color: var(--persona-accent, var(--brand)); }
  .ps-item .k { font-size: 2.95cqi; color: var(--muted); margin-top: 0.7cqi; font-weight: 600; }
  .poster-quote {
    margin-top: 2.6cqi;
    margin-bottom: auto;
    font-size: 3.55cqi;
    line-height: 1.72;
    color: var(--muted);
    border-left: 3.5px solid var(--persona-accent, var(--brand));
    padding-left: 3.6cqi;
  }
  .poster-quote b { color: var(--ink); }

  @media (max-width: 600px) {
    .side-controls { display: none; }
    .phone { height: calc(100vh - 78px); border-radius: 22px; }
  }
</style>
</head>
<body>
  <nav class="top-nav" id="topNav"></nav>

  <div class="stage-shell">
    <div class="phone" id="phone">
      <div class="slides" id="slides"></div>
    </div>
    <div class="side-controls">
      <button class="arrow-btn" id="prevBtn" title="上一页">▲</button>
      <div class="dots" id="dots"></div>
      <button class="arrow-btn" id="nextBtn" title="下一页">▼</button>
    </div>
  </div>

<script>
const D = __REPORT_DATA__;

const PAGE_LABELS = ["总览", "四季", "时段", "年历", "深夜/节日", "色彩/视角", "终章"];
const TOTAL_PAGES = PAGE_LABELS.length;
let cur = 0;

function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstChild;
}

function foot(idx, tip = "上滑继续") {
  const pct = ((idx + 1) / TOTAL_PAGES) * 100;
  return `<div class="pg-foot">
    <div class="progress-track"><div class="progress-bar" style="width:${pct}%"></div></div>
    <div class="foot-row"><span>${(D.meta && D.meta.device_label) || "年度影像"} · ${D.year || 2026}年度报告</span><span class="pg-no">${String(idx+1).padStart(2,"0")} / 0${TOTAL_PAGES} · ${tip}</span></div>
  </div>`;
}

const ov = D.overview;
const sz = D.seasons;
const cal = D.calendar;
const tm = D.time;
const mo = D.moments;
const hw = D.hardware;
const cl = D.colors;

const SEASONS_META = {
  spring: { label: "春", color: "#0B7D5C", tag: "有花在盛开", months: "3–5月" },
  summer: { label: "夏", color: "#C21D63", tag: "闪闪发光✨", months: "6–8月" },
  autumn: { label: "秋", color: "#A95B14", tag: "故事正在发生", months: "9–11月" },
  winter: { label: "冬", color: "#3B5BFF", tag: "住在时间之外", months: "12–2月" },
};

const slidesRoot = document.getElementById("slides");

// ---------- P01 总览 ----------
slidesRoot.appendChild(el(`
<section class="slide">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow">QUARK AI GLASSES · 2026</div>
      <div class="p-title">100种瞬间<br/>微笑在你的<span class="hl">眼睛</span>里</div>
      <div class="p-sub" style="text-align:right;letter-spacing:0.04em;">__SUBTITLE_PLACEHOLDER__</div>
    </div>
    <div class="hero-stat">
      <div class="hero-num-big num">${(ov.photos + ov.videos).toLocaleString()}</div>
      <div class="hero-unit">个纯净第一视角影像素材</div>
    </div>
    <div class="ov-grid">
      <div class="card ov-card">
        <div class="k">定格照片</div>
        <div class="v num">${ov.photos.toLocaleString()}</div>
        <div class="d">${ov.photo_gb} GB</div>
      </div>
      <div class="card ov-card">
        <div class="k">第一视角视频</div>
        <div class="v num">${ov.videos.toLocaleString()}</div>
        <div class="d">${ov.video_gb} GB</div>
      </div>
      <div class="card ov-card">
        <div class="k">陪伴记录天数</div>
        <div class="v num">${ov.active_days}</div>
        <div class="d">最长连续 ${cal.max_streak} 天</div>
      </div>
      <div class="card ov-card">
        <div class="k">日常佩戴占比</div>
        <div class="v num">${ov.weekday_pct}%</div>
        <div class="d">工作日 ${ov.weekday_count} / 周末 ${ov.weekend_count}</div>
      </div>
    </div>
    <div class="note-pill">
      时间跨度：<b>${ov.first_date}</b> 至 <b>${ov.last_date}</b> · 累计 <b>${ov.total_gb} GB</b><br/>
      已自动剔除回收站残留 ${D.dedup.trashed_skipped} 个与重复 ${D.dedup.duplicate_skipped} 个
    </div>
    ${foot(0)}
  </div>
</section>`));

// ---------- P02 四季占比（柔和 Pastel 嵌卡 + 千问蓝母版） ----------
const sOrder = ["spring", "summer", "autumn", "winter"].sort((a, b) => sz.ratios[b] - sz.ratios[a]);
const l1 = Math.min(48.5, Math.max(36.9, 36.9 + ((sz.ratios[sOrder[0]] - 30) / 25) * 13.1));
const rSum = sz.ratios[sOrder[2]] + sz.ratios[sOrder[3]] || 1;
const l2 = l1 + (100 - l1) * Math.min(0.66, Math.max(0.42, sz.ratios[sOrder[2]] / rSum));

function szTxt(slot, key, posStyle) {
  const m = SEASONS_META[key];
  const align = (slot === "top" || slot === "bottomLeft") ? "left" : "right";
  return `<div class="sz-txt ${align}" style="${posStyle}">
    <div class="sz-ch" style="color:${m.color}">${m.label}</div>
    <div class="sz-pct">${sz.ratios[key]}%</div>
    <div class="sz-tag">${m.tag}</div>
    <div class="sz-sub">${sz.counts[key]} 张 · ${m.months}</div>
  </div>`;
}

slidesRoot.appendChild(el(`
<section class="slide">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow">SEASON RATIO · 四季分布</div>
      <div class="p-title">你的2026<br/><span class="hl">四季故事</span>时间线</div>
      <div class="p-sub"><b>${SEASONS_META[sOrder[0]].label}天</b>是按下快门最多的季节（${sz.counts[sOrder[0]]} 张）</div>
    </div>
    <div class="sz-frame">
      <div class="sz-blk" data-s="${sOrder[0]}" style="left:0;top:0;width:100%;height:${l1+0.25}%"></div>
      <div class="sz-blk" data-s="${sOrder[1]}" style="left:0;top:${l1}%;width:50.25%;height:${100-l1}%"></div>
      <div class="sz-blk" data-s="${sOrder[2]}" style="left:50%;top:${l1}%;width:50%;height:${l2-l1+0.25}%"></div>
      <div class="sz-blk" data-s="${sOrder[3]}" style="left:50%;top:${l2}%;width:50%;height:${100-l2}%"></div>
      <canvas id="seasonDots" width="1125" height="1900"></canvas>
      <div class="sz-fig" style="top:calc(${l1}% - 15.5cqi - 1.2%)">
        <svg viewBox="0 0 180 180" width="100%" height="100%">
          <defs>
            <radialGradient id="sAura" cx="50%" cy="46%" r="50%"><stop offset="0%" stop-color="#fff" stop-opacity=".95"/><stop offset="100%" stop-color="#3B5BFF" stop-opacity="0"/></radialGradient>
          </defs>
          <ellipse cx="88" cy="162" rx="44" ry="5" fill="rgba(59,91,255,.14)"/>
          <circle cx="84" cy="96" r="52" fill="url(#sAura)"/>
          <path d="M90 88 C112 80,128 96,162 84 C146 98,126 104,102 96 Z" fill="rgba(255,255,255,.86)"/>
          <circle cx="84" cy="64" r="13.5" fill="#fff"/>
          <path d="M80 86 Q63 82 52 98 Q49 102 53 104 Q66 92 80 94 Z" fill="#fff"/>
          <path d="M88 86 Q104 82 114 96 Q117 100 112 102 Q100 92 88 94 Z" fill="#fff"/>
          <path d="M74 84 C74 79 94 79 94 84 L96 122 C96 126 72 126 72 122 Z" fill="#fff"/>
          <path d="M76 121 L72 158 C72 162 81 162 81 158 L83 126 Z" fill="#fff"/>
          <path d="M92 121 L96 158 C96 162 87 162 87 158 L85 126 Z" fill="#fff"/>
        </svg>
      </div>
      ${szTxt("top", sOrder[0], `bottom:${100-l1+3.2}%`)}
      ${szTxt("bottomLeft", sOrder[1], `bottom:6%`)}
      ${szTxt("rightTop", sOrder[2], `bottom:${100-l2+3.2}%`)}
      ${szTxt("rightBottom", sOrder[3], `bottom:6%`)}
    </div>
    ${foot(1)}
  </div>
</section>`));

// ---------- P03 最爱拍照时间（千问蓝刻度盘） ----------
const topP = [...tm.periods_6].sort((a, b) => b.count - a.count)[0];
const maxP = Math.max(...tm.periods_6.map(p => p.count)) || 1;
const maxH = Math.max(...tm.hours_24) || 1;
let dialLines = "";
for (let h = 0; h < 24; h++) {
  const ang = (h / 24) * Math.PI * 2 - Math.PI / 2;
  const v = tm.hours_24[h];
  const len = v === 0 ? 5 : Math.max(8, (v / maxH) * 56);
  const x1 = 180 + Math.cos(ang) * 98, y1 = 180 + Math.sin(ang) * 98;
  const x2 = 180 + Math.cos(ang) * (98 + len), y2 = 180 + Math.sin(ang) * (98 + len);
  const isPeak = h === tm.peak_hour;
  const isAft = h >= 14 && h < 18;
  const col = isPeak ? "#243FCC" : isAft ? "#3B5BFF" : v === 0 ? "#E3E8F6" : "#B6C4EE";
  dialLines += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="${isPeak?11:isAft?9:7}" stroke-linecap="round"/>`;
  if (h % 3 === 0) {
    const lx = 180 + Math.cos(ang) * 170, ly = 180 + Math.sin(ang) * 170 + 4;
    dialLines += `<text x="${lx}" y="${ly}" text-anchor="middle" font-size="12" font-weight="${isAft?800:600}" fill="${isAft?'#3B5BFF':'#8F98AD'}">${String(h).padStart(2,"0")}</text>`;
  }
}
const p6Rows = tm.periods_6.map(p => {
  const pct = (p.count * 100 / tm.photos_dated).toFixed(1);
  const w = (p.count / maxP) * 100;
  return `<div class="p6-row ${p.key === topP.key ? "top" : ""}">
    <div class="p6-lbl">${p.key}</div>
    <div class="p6-trk"><div class="p6-fill" style="width:${w}%"></div></div>
    <div class="p6-val">${pct}%</div>
  </div>`;
}).join("");

slidesRoot.appendChild(el(`
<section class="slide">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow">FAVORITE TIME · 拍照时段</div>
      <div class="p-title">你最爱的<br/><span class="hl">拍照时间</span></div>
      <div class="p-sub">在 <b>${tm.photos_dated.toLocaleString()}</b> 张有时间戳照片里，<b>${(topP.count*100/tm.photos_dated).toFixed(1)}%</b> 留给了${topP.key}</div>
    </div>
    <div class="tm-hero-row">
      <div class="word">${topP.key}</div>
      <div class="rng">${topP.range.replace("–", ":00–")}:00</div>
    </div>
    <div class="card tm-card">
      <div class="tm-dial-wrap">
        <svg viewBox="0 0 360 360">
          <circle cx="180" cy="180" r="94" fill="#F4F6FD" stroke="#E4E9F7" stroke-width="1.5"/>
          <circle cx="180" cy="180" r="154" fill="none" stroke="#EAEFF9" stroke-width="1"/>
          ${dialLines}
        </svg>
        <div class="tm-center">
          <div class="t1">峰值快门</div>
          <div class="t2">${String(tm.peak_hour).padStart(2,"0")}:00</div>
          <div class="t3">${tm.peak_hour_count} 张 · ${(tm.peak_hour_count*100/tm.photos_dated).toFixed(1)}%</div>
        </div>
      </div>
    </div>
    <div class="card p6-card">${p6Rows}</div>
    ${foot(2)}
  </div>
</section>`));

// ---------- P04 365天热力年历 + 月度脉冲 ----------
const hmCells = [];
const startDt = new Date("2025-12-01T00:00:00");
for (let i = 0; i < 364; i++) {
  const dt = new Date(startDt.getTime() + i * 86400000);
  const key = dt.toISOString().slice(0, 10);
  const c = cal.daily[key] || 0;
  const lvl = c === 0 ? "" : c < 5 ? "hm-l1" : c < 15 ? "hm-l2" : c < 40 ? "hm-l3" : "hm-l4";
  hmCells.push(`<div class="hm-cell ${lvl}" title="${key}: ${c}"></div>`);
}
const maxM = Math.max(...cal.monthly.map(x => x.count)) || 1;
const mBars = cal.monthly.map(x => {
  const hp = x.count === 0 ? 3 : Math.max(6, (x.count / maxM) * 100);
  const isPeak = x.month === cal.peak_month.month;
  const lbl = x.month.slice(5);
  return `<div class="m-col" title="${x.month}: ${x.count}"><div class="m-bar ${isPeak?"peak":""}" style="height:${hp}%"></div><span class="m-lbl">${lbl}</span></div>`;
}).join("");

slidesRoot.appendChild(el(`
<section class="slide">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow">CALENDAR · 陪伴年历</div>
      <div class="p-title">365天里，你有<span class="hl">${ov.active_days}天</span><br/>戴着它记录世界</div>
    </div>
    <div class="cal-stats">
      <div class="card cal-box"><div class="v">${cal.max_streak}</div><div class="k">最长连续(天)</div></div>
      <div class="card cal-box"><div class="v">${cal.peak_month.month.slice(5)}月</div><div class="k">最高产月份</div></div>
      <div class="card cal-box"><div class="v">${cal.top_5_days[0].count}</div><div class="k">单日最高(个)</div></div>
    </div>
    <div class="card heatmap-card">
      <div class="hm-head"><span>年度拍摄热力图</span><span>${cal.streak_start.slice(5)} ~ ${cal.streak_end.slice(5)} 连拍 ${cal.max_streak} 天</span></div>
      <div class="hm-grid">${hmCells.join("")}</div>
    </div>
    <div class="card month-card">
      <div class="hm-head" style="margin-bottom:0"><span>12 个月影像脉冲</span><span>峰值 ${cal.peak_month.month}（${cal.peak_month.count}）</span></div>
      <div class="m-bars">${mBars}</div>
    </div>
    <div class="note-pill">
      <b>高产 TOP 3</b>：${cal.top_5_days.slice(0,3).map(d => `${d.date.slice(5)}（${d.count} 个）`).join(" · ")}
    </div>
    ${foot(3)}
  </div>
</section>`));

// ---------- P05 深夜与节日时刻 ----------
const festHtml = mo.festivals.map(f => `
  <div class="card fest-item">
    <div><div class="fn">${f.name}</div><div class="fd">${f.date}</div></div>
    <div class="fc">${f.count} 个</div>
  </div>`).join("");

slidesRoot.appendChild(el(`
<section class="slide">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow">MOMENTS · 深夜与节日</div>
      <div class="p-title">当城市安静下来<br/>你仍按下<span class="hl">${mo.late_night_count}次</span>快门</div>
    </div>
    <div class="card night-hero">
      <div class="nh-top">
        <div class="nh-big">${mo.late_night_count}</div>
        <div class="nh-label">次深夜记录（23:00–04:59）</div>
      </div>
      <div class="nh-row"><span>新年第 1 次快门</span><b class="num">${(mo.first_year_time || mo.first_2026_time || '').slice(5)}</b></div>
      <div class="nh-row"><span>最贴近零点的瞬间</span><b class="num">${mo.earliest_midnight_time.slice(5)}</b></div>
    </div>
    <div class="fest-title">那些值得纪念的节假日</div>
    <div class="fest-list">${festHtml}</div>
    ${foot(4)}
  </div>
</section>`));

// ---------- P06 年度色彩光谱 & 第一视角彩蛋 ----------
const hueStrip = cl.hues.map(h => `<div class="hue-seg" style="width:${h.pct}%;background:${h.hex}" title="${h.name} ${h.pct}%"></div>`).join("");
const palChips = cl.palette.map(c => `<div class="pal-chip" style="background:${c}" title="${c}"></div>`).join("");

slidesRoot.appendChild(el(`
<section class="slide">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow">SPECTRUM & OPTICS · 色彩与视角</div>
      <div class="p-title">你的2026<br/><span class="hl">镜头色卡</span></div>
      <div class="p-sub">抽样 <b>${cl.samples}</b> 张${(D.meta && D.meta.device_label) || "年度影像"}照片提取的真实主色光谱</div>
    </div>
    <div class="card color-card">
      <div class="hue-strip">${hueStrip}</div>
      <div class="hue-top">
        <div class="hue-dot" style="background:${cl.top_hue.hex}"></div>
        <div>
          <div style="font-size:4.1cqi;font-weight:800;color:var(--ink)">年度主色相 · ${cl.top_hue.name}</div>
          <div style="font-size:2.9cqi;color:var(--muted);margin-top:.5cqi">占比 ${cl.top_hue.pct}% · 与${topP.key} ${String(tm.peak_hour).padStart(2,"0")}:00 光线呼应</div>
        </div>
      </div>
      <div class="pal-row">${palChips}</div>
    </div>
    <div class="hw-title">${((hw.roll_count || 0) + (hw.pitch_count || 0) > 0) ? "AI 眼镜专属「第一视角」彩蛋" : "年度拍摄亮点彩蛋"}</div>
    <div class="hw-grid">
      ${((hw.roll_count || 0) + (hw.pitch_count || 0) > 0)
        ? `<div class="card hw-box"><div class="v">${hw.roll_count}</div><div class="k">横滚防抖 (_roll)</div></div>
      <div class="card hw-box"><div class="v">${hw.pitch_count}</div><div class="k">俯仰矫正 (_pitch)</div></div>`
        : `<div class="card hw-box"><div class="v">${cal.top_5_days && cal.top_5_days[0] ? cal.top_5_days[0].count : 0}</div><div class="k">单日最高定格</div></div>
      <div class="card hw-box"><div class="v">${ov.active_days}</div><div class="k">活跃拍摄天数</div></div>`}
      <div class="card hw-box"><div class="v">${hw.max_burst_count}</div><div class="k">单分钟最高连拍</div></div>
      <div class="card hw-box"><div class="v">${(hw.top_videos && hw.top_videos[0]) ? hw.top_videos[0].mb : 0} MB</div><div class="k">最大单条视频</div></div>
    </div>
    <div class="scene-slot">
      ${D.scenes ? "已接入离线 AI 场景分类" : "预留槽位：后续如跑本机离线 AI 场景打标，只需回填 <b>report_data.json</b> 的 <code>scenes</code> 字段即可自动升级。"}
    </div>
    ${foot(5)}
  </div>
</section>`));

// ---------- P07 拍照人格终章海报（按时段/色相动态切换主题色） ----------
const PERSONA_THEMES = {
  "下午": {
    name: "午后暖光｜ ENFP快乐导演",
    bg: "linear-gradient(145deg, #FF9A44 0%, #F26E46 54%, #DC4F5A 100%)",
    accent: "#E3623B",
    shadow: "rgba(242,110,70,0.34)"
  },
  "晚上": {
    name: "暮色灯火<br/>城市诗人",
    bg: "linear-gradient(145deg, #615CED 0%, #8354E8 55%, #C056B6 100%)",
    accent: "#7255E8",
    shadow: "rgba(114,85,232,0.34)"
  },
  "深夜": {
    name: "凌晨漫游<br/>星光捕手",
    bg: "linear-gradient(145deg, #1E2A78 0%, #3743B8 55%, #5E68E6 100%)",
    accent: "#3743B8",
    shadow: "rgba(55,67,184,0.34)"
  },
  "早晨": {
    name: "晨光早行<br/>微风记录者",
    bg: "linear-gradient(145deg, #27B09B 0%, #3498DB 55%, #5A7CFF 100%)",
    accent: "#269E99",
    shadow: "rgba(38,158,153,0.3)"
  },
  "default": {
    name: "全时记录<br/>第一视角玩家",
    bg: "linear-gradient(145deg, #3B5BFF 0%, #5270FF 55%, #6B86FF 100%)",
    accent: "#3B5BFF",
    shadow: "rgba(59,91,255,0.28)"
  }
};
const pTheme = PERSONA_THEMES[topP.key] || PERSONA_THEMES.default;

slidesRoot.appendChild(el(`
<section class="slide" style="--persona-bg:${pTheme.bg};--persona-accent:${pTheme.accent};--persona-shadow:${pTheme.shadow}">
  <div class="noise"></div>
  <div class="page-inner">
    <div class="page-head">
      <div class="eyebrow" style="color:${pTheme.accent}">SUMMARY · 年度影像人格</div>
      <div class="p-title">你的2026<br/><span class="hl" style="color:${pTheme.accent}">影像人格</span></div>
    </div>
    <div class="poster-card">
      <div class="persona-badge">${(D.meta && D.meta.device_label) || "年度影像"} · ${D.year || 2026}</div>
      <div class="persona-name">${pTheme.name}</div>
      <div class="tags-wrap">
        <div class="tag-chip">#${tm.peak_hour}点黄金快门</div>
        <div class="tag-chip">#${cl.top_hue.name}色调控</div>
        <div class="tag-chip">#${cal.peak_month.month.slice(5)}月爆拍狂人</div>
        <div class="tag-chip">#${((hw.roll_count || 0) + (hw.pitch_count || 0) > 0) ? "第一视角记录者" : "光影收藏家"}</div>
      </div>
    </div>
    <div class="poster-stats">
      <div class="card ps-item"><div class="v num">${ov.photos.toLocaleString()}</div><div class="k">年度定格照片</div></div>
      <div class="card ps-item"><div class="v num">${ov.videos.toLocaleString()}</div><div class="k">记录视频片段</div></div>
      <div class="card ps-item"><div class="v num">${ov.active_days} 天</div><div class="k">陪伴记录天数</div></div>
      <div class="card ps-item"><div class="v num">${ov.total_gb} GB</div><div class="k">累计影像体积</div></div>
    </div>
    <div class="poster-quote">
      你偏爱${topP.key} <b>${topP.range.replace("–", ":00–")}:00</b> 的柔和日光，用镜头记下了 <b>${(ov.photos + ov.videos).toLocaleString()}</b> 个不可复制的瞬间。<br/>
      2027，继续把目光交给值得留住的风景。
    </div>
    ${foot(6, "可直接截图分享")}
  </div>
</section>`));

// 导航栏与圆点
const topNav = document.getElementById("topNav");
const dotsWrap = document.getElementById("dots");
PAGE_LABELS.forEach((lbl, i) => {
  const btn = el(`<button class="nav-pill ${i===0?"active":""}">${i+1}. ${lbl}</button>`);
  btn.onclick = () => goTo(i);
  topNav.appendChild(btn);

  const d = el(`<button class="dot-i ${i===0?"active":""}" title="${lbl}"></button>`);
  d.onclick = () => goTo(i);
  dotsWrap.appendChild(d);
});

function goTo(idx) {
  cur = Math.max(0, Math.min(TOTAL_PAGES - 1, idx));
  slidesRoot.style.transform = `translateY(-${cur * 100}%)`;
  document.querySelectorAll(".nav-pill").forEach((b, i) => b.classList.toggle("active", i === cur));
  document.querySelectorAll(".dot-i").forEach((b, i) => b.classList.toggle("active", i === cur));
  document.getElementById("prevBtn").disabled = cur === 0;
  document.getElementById("nextBtn").disabled = cur === TOTAL_PAGES - 1;
}
document.getElementById("prevBtn").onclick = () => goTo(cur - 1);
document.getElementById("nextBtn").onclick = () => goTo(cur + 1);

// 键盘与滚轮翻页
window.addEventListener("keydown", e => {
  if (e.key === "ArrowDown" || e.key === "PageDown" || e.key === " ") goTo(cur + 1);
  if (e.key === "ArrowUp" || e.key === "PageUp") goTo(cur - 1);
});
let wheelLock = false;
document.getElementById("phone").addEventListener("wheel", e => {
  e.preventDefault();
  if (wheelLock || Math.abs(e.deltaY) < 16) return;
  wheelLock = true;
  goTo(cur + (e.deltaY > 0 ? 1 : -1));
  setTimeout(() => wheelLock = false, 500);
}, { passive: false });

// 手机触摸上下滑
let touchY = null;
const phone = document.getElementById("phone");
phone.addEventListener("touchstart", e => { touchY = e.touches[0].clientY; }, { passive: true });
phone.addEventListener("touchend", e => {
  if (touchY === null) return;
  const dy = touchY - e.changedTouches[0].clientY;
  touchY = null;
  if (Math.abs(dy) > 42) goTo(cur + (dy > 0 ? 1 : -1));
}, { passive: true });

// P02 四季柔和粒子
(function initSeasonDots() {
  const cvs = document.getElementById("seasonDots");
  const ctx = cvs.getContext("2d");
  const W = 1125, H = 1900;
  const colors = { spring: "#7ed9b4", summer: "#f59ec0", autumn: "#f2ae6e", winter: "#ffffff" };
  let seed = 20261210 >>> 0;
  const rand = () => { seed = (seed + 1831565813) >>> 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (Math.imul(t ^ (t >>> 7), 61 | t) + t) >>> 0; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const dots = Array.from({ length: 42 }, () => ({ x: rand()*W, y: rand()*H, r: 4+rand()*5, sp: 0.6+rand()*0.9, a: 0.65+rand()*0.25 }));
  function sAt(x, y) {
    const ly1 = H * (l1 / 100), ly2 = H * (l2 / 100);
    if (y < ly1) return sOrder[0];
    if (x < W / 2) return sOrder[1];
    return y < ly2 ? sOrder[2] : sOrder[3];
  }
  function tick() {
    ctx.clearRect(0, 0, W, H);
    for (const d of dots) {
      d.x += d.sp * 0.4; d.y += d.sp * 0.85;
      if (d.x > W + 20 || d.y > H + 20) { d.x = rand()*W*0.7 - 40; d.y = -20; }
      ctx.globalAlpha = d.a;
      ctx.fillStyle = colors[sAt(d.x, d.y)];
      ctx.beginPath(); ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(tick);
  }
  tick();
})();

goTo(0);
</script>
</body>
</html>
"""

def main():
    ap = argparse.ArgumentParser(description="Build 7-page offline annual report H5 from JSON stats.")
    ap.add_argument("--data", required=True, help="Input report_data.json path.")
    ap.add_argument("--out", required=True, help="Output HTML path.")
    ap.add_argument("--brand", default="#3B5BFF", help="Primary hex brand color.")
    ap.add_argument("--subtitle", default="—— 替换为你的歌词或引用出处", help="P01 subtitle.")
    args = ap.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    html = TEMPLATE.replace("__DATA_JSON__", json.dumps(data, ensure_ascii=False))
    html = html.replace("#3B5BFF", args.brand)
    html = html.replace("__SUBTITLE_PLACEHOLDER__", args.subtitle)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"OK: {out} ({len(html):,} chars)")

if __name__ == "__main__":
    main()
