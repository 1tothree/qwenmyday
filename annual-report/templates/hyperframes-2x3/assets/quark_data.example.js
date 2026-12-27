// Placeholder synthetic dataset for template preview (zero personal data).
// Replace with output from: python annual-report/scripts/build_report_data.py --out-js assets/quark_data.js
window.QUARK_DATA = {
  generated_at: "2026-12-27 12:00:00",
  year: 2026,
  source_dir: "<LOCAL_MEDIA_DIR>",
  dedup: { raw_media: 1200, trashed_skipped: 2, duplicate_skipped: 5, clean_total: 1193 },
  overview: {
    photos: 980,
    videos: 213,
    total_gb: 24.5,
    photo_gb: 2.2,
    video_gb: 22.3,
    active_days: 112,
    first_date: "2025-12-01",
    last_date: "2026-11-30",
    weekday_count: 820,
    weekend_count: 373,
    weekday_pct: 68.7
  },
  seasons: {
    counts: { spring: 220, summer: 180, autumn: 350, winter: 230 },
    ratios: { spring: 22, summer: 18, autumn: 36, winter: 24 }
  },
  calendar: {
    daily: { "2026-01-01": 12, "2026-05-01": 28, "2026-10-01": 42, "2026-10-14": 68 },
    max_streak: 8,
    streak_start: "2026-10-01",
    streak_end: "2026-10-08",
    top_5_days: [{ date: "2026-10-14", count: 68 }],
    monthly: [
      { month: "2025-12", count: 62 }, { month: "2026-01", count: 78 },
      { month: "2026-02", count: 95 }, { month: "2026-03", count: 70 },
      { month: "2026-04", count: 84 }, { month: "2026-05", count: 110 },
      { month: "2026-06", count: 65 }, { month: "2026-07", count: 58 },
      { month: "2026-08", count: 72 }, { month: "2026-09", count: 118 },
      { month: "2026-10", count: 265 }, { month: "2026-11", count: 116 }
    ],
    peak_month: { month: "2026-10", count: 265 }
  },
  time: {
    photos_dated: 980,
    hours_24: [8,3,2,1,1,6,14,22,38,52,64,70,58,66,95,128,112,92,68,45,25,18,12,8],
    peak_hour: 15,
    peak_hour_count: 128,
    periods_6: [
      { key: "早晨", range: "05–08", count: 42 },
      { key: "上午", range: "08–11", count: 154 },
      { key: "中午", range: "11–14", count: 194 },
      { key: "下午", range: "14–18", count: 427 },
      { key: "晚上", range: "18–22", count: 156 },
      { key: "深夜", range: "22–05", count: 27 }
    ]
  },
  moments: {
    late_night_count: 24,
    first_year_time: "2026-01-01 00:02:18",
    earliest_midnight_time: "2026-10-03 00:00:12",
    festivals: [
      { date: "2026-01-01", name: "元旦跨年", count: 12 },
      { date: "2026-05-01", name: "五一劳动节", count: 28 },
      { date: "2026-10-01", name: "国庆节", count: 42 }
    ]
  },
  hardware: {
    roll_count: 120,
    pitch_count: 48,
    max_burst_minute: "2026-05-01 15:22",
    max_burst_count: 6,
    top_videos: [{ name: "VID_EXAMPLE.mp4", mb: 320.5 }]
  },
  colors: {
    samples: 200,
    top_hue: { name: "暖橙", hex: "#f28c4b", count: 4800, pct: 30.0 },
    hues: [
      { name: "绯红", hex: "#e85d6f", pct: 18 },
      { name: "暖橙", hex: "#f28c4b", pct: 30 },
      { name: "琥珀", hex: "#f2b84b", pct: 12 },
      { name: "森绿", hex: "#4db87a", pct: 14 },
      { name: "蔚蓝", hex: "#4c88e8", pct: 18 },
      { name: "靛紫", hex: "#6b6be8", pct: 8 }
    ],
    palette: ["#2d3142","#4f5d75","#f28c4b","#f2b84b","#4c88e8","#90b0d0","#d0b090","#bfc0c0"]
  },
  scenes: null
};
