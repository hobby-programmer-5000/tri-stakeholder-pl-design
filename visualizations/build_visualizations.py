"""Generate interactive Ben Dicken / @axeng200-style Ping-Pong Ball Race HTML and publication-grade PNG/SVG figures."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_JSON = ROOT / "benchmarks" / "results" / "benchmark_results.json"
VIZ_DIR = ROOT / "visualizations"

LANG_COLORS = {
    "verispec": "#7C3AED",  # vibrant violet (featured black pill)
    "c": "#2563EB",         # bright blue
    "cpp": "#EC4899",       # hot pink / magenta
    "rust": "#F97316",      # orange
    "zig": "#84CC16",       # lime green
    "csharp": "#9333EA",    # purple
    "go": "#06B6D4",        # cyan / teal
    "swift": "#4F46E5",     # indigo
    "java": "#EF4444",      # coral red
    "node": "#16A34A",      # emerald green
    "bun": "#FDE68A",       # cream / beige
    "python": "#EAB308",    # yellow / gold
}

LANG_BADGE = {
    "verispec": "VS",
    "c": "C",
    "cpp": "C++",
    "rust": "Rs",
    "zig": "Zig",
    "csharp": "C#",
    "go": "Go",
    "swift": "Sw",
    "java": "Jv",
    "node": "JS",
    "bun": "Bn",
    "python": "Py",
}


def build_html(data: dict) -> str:
    embedded_json = json.dumps(data)
    colors_json = json.dumps(LANG_COLORS)
    badges_json = json.dumps(LANG_BADGE)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Tri-Stakeholder PL Benchmark — 12 Languages × 5 Domains</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: #ffffff;
    color: #111827;
    margin: 0;
    padding: 28px 24px 48px;
  }}
  .container {{ max-width: 1020px; margin: 0 auto; }}
  h1 {{ font-size: 30px; font-weight: 800; margin: 0 0 8px; letter-spacing: -0.02em; }}
  .subtitle {{
    color: #4b5563; font-size: 15px; line-height: 1.5; margin: 0 0 18px;
    max-width: 820px;
  }}
  .controls {{
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px;
  }}
  .tab-btn {{
    border: 1px solid #d1d5db; background: #f9fafb; color: #1f2937;
    padding: 7px 13px; border-radius: 8px; font-size: 13px; font-weight: 600;
    cursor: pointer; transition: all 0.12s;
  }}
  .tab-btn:hover {{ background: #e5e7eb; }}
  .tab-btn.active {{ background: #111827; color: #ffffff; border-color: #111827; }}
  .ctrl-sep {{ width: 1px; height: 22px; background: #d1d5db; margin: 0 4px; }}
  .action-btn {{
    border: 1px solid #111827; background: #ffffff; color: #111827;
    padding: 6px 12px; border-radius: 8px; font-size: 13px; font-weight: 600;
    cursor: pointer;
  }}
  .action-btn:hover {{ background: #f3f4f6; }}
  .mode-pill {{
    display: inline-flex; border: 1px solid #d1d5db; border-radius: 8px; overflow: hidden;
  }}
  .mode-pill button {{
    border: none; background: #f9fafb; padding: 6px 11px; font-size: 12px; font-weight: 600;
    cursor: pointer; color: #374151;
  }}
  .mode-pill button.active {{ background: #7c3aed; color: #ffffff; }}

  .arena-wrap {{
    background: #ebebeb;
    border: 1.5px solid #111111;
    border-radius: 8px;
    padding: 14px 16px;
    position: relative;
  }}
  canvas {{ display: block; width: 100%; height: auto; }}
  .legend-bar {{
    display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px;
    margin-top: 10px; font-size: 12.5px; color: #4b5563;
  }}
  .section-title {{ font-size: 20px; font-weight: 700; margin: 32px 0 10px; }}
  table {{
    width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px;
  }}
  th, td {{
    border: 1px solid #e5e7eb; padding: 8px 10px; text-align: right;
  }}
  th {{ background: #f9fafb; font-weight: 700; color: #111827; }}
  th:first-child, td:first-child {{ text-align: left; font-weight: 600; }}
  tr.featured {{ background: #f5f3ff; }}
  tr.featured td:first-child {{ color: #5b21b6; font-weight: 800; }}
  .pill-tag {{
    display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 11px;
    font-weight: 700; color: #111827;
  }}
  .credit {{
    margin-top: 28px; padding-top: 14px; border-top: 1px solid #e5e7eb;
    font-size: 12.5px; color: #6b7280; line-height: 1.55;
  }}
</style>
</head>
<body>
<div class="container">
  <h1 id="raceTitle">How balanced is a Tri-Stakeholder language?</h1>
  <p class="subtitle" id="raceSubtitle">
    Same 5 domain workloads (Compute, Data Structures, Streaming I/O, Multi-Core Concurrency, Auditable Finance) with bit-for-bit identical checksums across 12 languages. Each ball crosses in its program's time, so faster programs move faster.
  </p>

  <div class="controls">
    <button class="tab-btn active" data-tab="overall">Overall (5-Domain Total)</button>
    <button class="tab-btn" data-tab="d1_compute">D1 Compute</button>
    <button class="tab-btn" data-tab="d2_data">D2 Data/Mem</button>
    <button class="tab-btn" data-tab="d3_io">D3 I/O Stream</button>
    <button class="tab-btn" data-tab="d4_concurrent">D4 Concurrency</button>
    <button class="tab-btn" data-tab="d5_audit">D5 Audit/Finance</button>
    <button class="tab-btn" data-tab="build">Build Time</button>
    <div class="ctrl-sep"></div>
    <div class="mode-pill">
      <button id="modeWarm" class="active">Warm Steady</button>
      <button id="modeCold">Cold CLI</button>
    </div>
    <button class="action-btn" id="btnToggle">Pause</button>
    <button class="action-btn" id="btnReset">Reset</button>
  </div>

  <div class="arena-wrap">
    <canvas id="raceCanvas" width="980" height="580"></canvas>
  </div>
  <div class="legend-bar">
    <span id="metaLeft">Hardware: Intel Core i7-9750H (6C/12T) · 32 GB RAM · Windows</span>
    <span id="metaRight">Featured prototype: VeriSpec (black pill) — checked bounds, contracts &amp; effects enabled</span>
  </div>

  <h2 class="section-title">Cross-Domain Balance Matrix (Relative Slowdown vs. Fastest = 1.00×)</h2>
  <table id="balanceTable"></table>

  <div class="credit">
    Visualization inspired by Ben Dicken (@BenjDicken) and Ibro (@axeng200, x.com/axeng200/status/2126421896304750770), and motivated by the human-vs-machine debate sparked by kenji (@kenjinote, x.com/kenjinote/status/2127317663924056163).
  </div>
</div>

<script>
const BENCH = {embedded_json};
const COLORS = {colors_json};
const BADGES = {badges_json};
const DOMAINS = BENCH.metadata.domains;

let currentTab = "overall";
let timingMode = "warm"; // "warm" | "cold"
let running = true;
let elapsedMs = 0;
let lastTs = null;

const canvas = document.getElementById("raceCanvas");
const ctx = canvas.getContext("2d");

function getEntries() {{
  const langs = Object.keys(BENCH.summary);
  const items = langs.map(lang => {{
    const s = BENCH.summary[lang];
    let val = 0;
    let unit = "ms";
    if (currentTab === "overall") {{
      val = timingMode === "warm" ? s.total_warm_ms : s.total_cold_ms;
    }} else if (currentTab === "build") {{
      val = s.total_build_ms;
    }} else {{
      const d = BENCH.per_domain[lang][currentTab];
      val = timingMode === "warm" ? d.warm_ms_median : d.cold_ms_median;
    }}
    return {{
      lang,
      label: s.display,
      val,
      unit,
      featured: lang === "verispec",
      color: COLORS[lang] || "#6b7280",
      badge: BADGES[lang] || lang.slice(0,2).toUpperCase(),
    }};
  }});
  items.sort((a, b) => a.val - b.val);
  return items;
}}

let entries = getEntries();

function updateHeader() {{
  const titles = {{
    overall: "5-Domain Aggregate Speed — 12 Languages (Bit-for-Bit Parity)",
    d1_compute: "D1: Numerical 2D Heat Stencil (Compute)",
    d2_data: "D2: HashMap + Binary Min-Heap Dijkstra (Data & Memory)",
    d3_io: "D3: 300K Structured Log Streaming Pipeline (I/O & Parsing)",
    d4_concurrent: "D4: 6-Core Parallel CPU Pipeline (Concurrency)",
    d5_audit: "D5: Exact Fixed-Point Financial Settlement Engine (Auditable Logic)",
    build: "Clean Release Build Time (5-Domain Total)"
  }};
  document.getElementById("raceTitle").textContent = titles[currentTab] || "Benchmark";
  const modeStr = currentTab === "build"
    ? "Total clean release build time across all 5 domains (0ms for interpreted/script runtimes)."
    : (timingMode === "warm"
      ? "Warm steady-state execution time (per-iteration median after warmup). Each ball crosses the track in its program's time."
      : "Cold CLI wall-clock execution time (process startup + full execution median). Each ball crosses in its program's time.");
  document.getElementById("raceSubtitle").textContent = modeStr;
}}

function drawRoundRect(x, y, w, h, r) {{
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}}

function formatVal(v) {{
  if (v === 0) return "0ms";
  if (v >= 1000) return Math.round(v).toLocaleString() + "ms";
  if (v >= 10) return v.toFixed(1) + "ms";
  return v.toFixed(2) + "ms";
}}

function render() {{
  const W = canvas.width;
  const H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#ebebeb";
  ctx.fillRect(0, 0, W, H);

  const n = entries.length;
  const rowH = Math.floor((H - 20) / n);
  const badgeX = 12;
  const pillX = 56;
  const pillW = 215;
  const trackStart = pillX + pillW + 24;
  const trackEnd = W - 26;
  const trackSpan = trackEnd - trackStart;
  const radius = Math.min(18, Math.floor(rowH * 0.38));

  // Scale speed so fastest non-zero ball crosses once every ~950ms (readable & faithful to Ben Dicken pace)
  const nonZeroVals = entries.map(e => e.val).filter(v => v > 0.01);
  const fastest = nonZeroVals.length ? Math.min(...nonZeroVals) : 100;
  const timeScale = 950.0 / fastest;

  for (let i = 0; i < n; i++) {{
    const e = entries[i];
    const cy = 12 + i * rowH + rowH / 2;

    // Language icon square
    drawRoundRect(badgeX, cy - 15, 34, 30, 6);
    ctx.fillStyle = e.color;
    ctx.fill();
    ctx.strokeStyle = "#1f2937";
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.fillStyle = (e.lang === "bun" || e.lang === "python" || e.lang === "zig") ? "#111827" : "#ffffff";
    ctx.font = "bold 12px -apple-system, Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(e.badge, badgeX + 17, cy + 0.5);

    // Label pill (solid black for VeriSpec featured, charcoal gray for others)
    drawRoundRect(pillX, cy - 16, pillW, 32, 6);
    ctx.fillStyle = e.featured ? "#000000" : "#3f3f46";
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = (e.featured ? "700 " : "600 ") + "13px -apple-system, Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(`${{e.label}} (${{formatVal(e.val)}})`, pillX + pillW / 2, cy + 0.5);

    // Subtle guide lane
    ctx.strokeStyle = "rgba(0,0,0,0.06)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(trackStart, cy);
    ctx.lineTo(trackEnd, cy);
    ctx.stroke();

    // Ping-pong ball position
    let frac = 0;
    if (e.val <= 0.01) {{
      // 0ms (interpreted build time): sits peacefully at start
      frac = 0;
    }} else {{
      const crossMs = e.val * timeScale;
      const phase = (elapsedMs / crossMs) % 2.0;
      frac = phase <= 1.0 ? phase : (2.0 - phase);
    }}
    const bx = trackStart + frac * trackSpan;

    ctx.beginPath();
    ctx.arc(bx, cy, radius, 0, Math.PI * 2);
    ctx.fillStyle = e.color;
    ctx.fill();
    ctx.strokeStyle = "#111827";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }}
}}

function tick(ts) {{
  if (lastTs === null) lastTs = ts;
  const dt = ts - lastTs;
  lastTs = ts;
  if (running) {{
    elapsedMs += dt;
  }}
  render();
  requestAnimationFrame(tick);
}}

function renderBalanceTable() {{
  const tbl = document.getElementById("balanceTable");
  const sorted = Object.entries(BENCH.summary).sort((a, b) => a[1].gm_warm_slowdown - b[1].gm_warm_slowdown);
  let html = `<thead><tr>
    <th>Language</th>
    <th>D1 Compute</th><th>D2 Data</th><th>D3 I/O</th><th>D4 Concur.</th><th>D5 Audit</th>
    <th>GM Slowdown</th><th>Worst Domain</th><th>Build (5D)</th><th>Avg RSS</th><th>Avg Artifact</th>
  </tr></thead><tbody>`;
  for (const [lang, s] of sorted) {{
    const cls = lang === "verispec" ? ' class="featured"' : '';
    const r = s.warm_ratios;
    html += `<tr${{cls}}>
      <td>${{s.display}}</td>
      <td>${{r.d1_compute.toFixed(2)}}×</td>
      <td>${{r.d2_data.toFixed(2)}}×</td>
      <td>${{r.d3_io.toFixed(2)}}×</td>
      <td>${{r.d4_concurrent.toFixed(2)}}×</td>
      <td>${{r.d5_audit.toFixed(2)}}×</td>
      <td><strong>${{s.gm_warm_slowdown.toFixed(2)}}×</strong></td>
      <td>${{s.max_warm_slowdown.toFixed(2)}}×</td>
      <td>${{formatVal(s.total_build_ms)}}</td>
      <td>${{s.avg_peak_rss_mb.toFixed(1)}} MB</td>
      <td>${{s.avg_artifact_kb.toFixed(1)}} KB</td>
    </tr>`;
  }}
  html += "</tbody>";
  tbl.innerHTML = html;
}}

document.querySelectorAll(".tab-btn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentTab = btn.dataset.tab;
    entries = getEntries();
    elapsedMs = 0;
    updateHeader();
  }});
}});

document.getElementById("modeWarm").addEventListener("click", () => {{
  timingMode = "warm";
  document.getElementById("modeWarm").classList.add("active");
  document.getElementById("modeCold").classList.remove("active");
  entries = getEntries();
  elapsedMs = 0;
  updateHeader();
}});

document.getElementById("modeCold").addEventListener("click", () => {{
  timingMode = "cold";
  document.getElementById("modeCold").classList.add("active");
  document.getElementById("modeWarm").classList.remove("active");
  entries = getEntries();
  elapsedMs = 0;
  updateHeader();
}});

document.getElementById("btnToggle").addEventListener("click", (ev) => {{
  running = !running;
  ev.target.textContent = running ? "Pause" : "Play";
}});

document.getElementById("btnReset").addEventListener("click", () => {{
  elapsedMs = 0;
}});

updateHeader();
renderBalanceTable();
requestAnimationFrame(tick);
</script>
</body>
</html>
"""


def build_publication_figures(data: dict) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("matplotlib not installed; skipping static PNG/SVG generation.")
        return

    summary = data["summary"]
    domains = data["metadata"]["domains"]
    domain_labels = ["D1\nCompute", "D2\nData/Mem", "D3\nI/O Stream", "D4\nConcur.", "D5\nAudit"]

    langs_sorted = sorted(summary.keys(), key=lambda l: summary[l]["gm_warm_slowdown"])
    labels = [summary[l]["display"] for l in langs_sorted]

    # Figure 1: Cross-Domain Relative Slowdown Heatmap (log-colored for readability across 1x..100x)
    mat = np.array([[summary[l]["warm_ratios"][d] for d in domains] for l in langs_sorted])
    log_mat = np.log10(np.clip(mat, 1.0, 200.0))

    fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=220)
    im = ax.imshow(log_mat, aspect="auto", cmap="YlOrRd", vmin=0.0, vmax=2.1)
    ax.set_xticks(range(len(domains)))
    ax.set_xticklabels(domain_labels, fontsize=10, fontweight="bold")
    ax.set_yticks(range(len(langs_sorted)))
    ax.set_yticklabels(labels, fontsize=9.5)
    for i, l in enumerate(langs_sorted):
        if l == "verispec":
            ax.get_yticklabels()[i].set_fontweight("bold")
            ax.get_yticklabels()[i].set_color("#5B21B6")
        for j in range(len(domains)):
            val = mat[i, j]
            txt = f"{val:.2f}x" if val < 10 else f"{val:.1f}x"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5,
                    color="white" if log_mat[i, j] > 1.25 else "#111827",
                    fontweight="bold" if l == "verispec" else "normal")
    ax.set_title("Cross-Domain Warm Runtime Slowdown (Relative to Domain Fastest = 1.00x)", fontsize=11.5, fontweight="bold", pad=12)
    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.03)
    cbar.set_label("log10(Relative Slowdown)", fontsize=9)
    fig.tight_layout()
    fig.savefig(VIZ_DIR / "fig1_domain_slowdown_heatmap.png", dpi=220)
    fig.savefig(VIZ_DIR / "fig1_domain_slowdown_heatmap.svg")
    plt.close(fig)

    # Figure 2: Geometric Mean Warm vs Cold Slowdown + Worst-Case Bar Comparison
    fig, ax = plt.subplots(figsize=(9.0, 5.0), dpi=220)
    y = np.arange(len(langs_sorted))
    gms = [summary[l]["gm_warm_slowdown"] for l in langs_sorted]
    maxs = [summary[l]["max_warm_slowdown"] for l in langs_sorted]
    bar_colors = [LANG_COLORS[l] for l in langs_sorted]

    ax.barh(y - 0.18, gms, height=0.35, color=bar_colors, edgecolor="#111827", linewidth=0.8, label="Geometric Mean Slowdown (5 Domains)")
    ax.barh(y + 0.18, maxs, height=0.35, color="#9CA3AF", edgecolor="#111827", linewidth=0.6, alpha=0.75, label="Worst-Case Domain Slowdown")
    ax.set_xscale("log")
    ax.set_xlim(0.95, 700)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.5)
    for i, l in enumerate(langs_sorted):
        if l == "verispec":
            ax.get_yticklabels()[i].set_fontweight("bold")
            ax.get_yticklabels()[i].set_color("#5B21B6")
    ax.invert_yaxis()
    ax.set_xlabel("Relative Slowdown vs. Fastest Language per Domain (log scale, lower is better)", fontsize=9.5)
    ax.set_title("Cross-Domain Balance: Geometric Mean vs. Worst-Case Slowdown", fontsize=11.5, fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=9, framealpha=0.95)
    for i, (g, mx) in enumerate(zip(gms, maxs)):
        ax.text(g * 1.07, y[i] - 0.18, f"{g:.2f}x", va="center", fontsize=8, fontweight="bold" if langs_sorted[i] == "verispec" else "normal")
        ax.text(mx * 1.07, y[i] + 0.18, f"{mx:.2f}x", va="center", fontsize=8, color="#374151")
    fig.tight_layout()
    fig.savefig(VIZ_DIR / "fig2_cross_domain_balance.png", dpi=220)
    fig.savefig(VIZ_DIR / "fig2_cross_domain_balance.svg")
    plt.close(fig)

    # Figure 3: Build Time vs Peak RSS vs Runtime Scatter (collision-free offsets)
    offsets_build = {
        "python": (8, -2), "node": (8, 3), "bun": (8, -10),
        "java": (7, 4), "rust": (7, -9), "go": (7, 4),
        "c": (-14, 6), "cpp": (7, -6), "verispec": (-26, 7),
        "swift": (8, 7), "csharp": (8, -8), "zig": (-20, 8),
    }
    offsets_rss = {
        "python": (8, -2), "node": (-20, 7), "bun": (7, 4),
        "java": (7, 4), "rust": (8, -8), "go": (6, -8),
        "c": (-16, 4), "cpp": (7, 4), "verispec": (9, 5),
        "swift": (7, 5), "csharp": (7, 5), "zig": (7, 4),
    }
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.7), dpi=220)
    for l in langs_sorted:
        s = summary[l]
        is_vs = l == "verispec"
        mk = "*" if is_vs else "o"
        sz = 230 if is_vs else 75
        ax1.scatter(max(s["total_build_ms"], 10.0), s["gm_warm_slowdown"], s=sz, color=LANG_COLORS[l],
                    edgecolors="#111827", linewidths=1.2, marker=mk, zorder=5 if is_vs else 3)
        ox1, oy1 = offsets_build.get(l, (6, 4))
        ax1.annotate(LANG_BADGE[l], (max(s["total_build_ms"], 10.0), s["gm_warm_slowdown"]),
                     textcoords="offset points", xytext=(ox1, oy1), fontsize=8.5,
                     color="#5B21B6" if is_vs else "#111827",
                     fontweight="bold" if is_vs else "normal")

        ax2.scatter(s["avg_peak_rss_mb"], s["gm_warm_slowdown"], s=sz, color=LANG_COLORS[l],
                    edgecolors="#111827", linewidths=1.2, marker=mk, zorder=5 if is_vs else 3)
        ox2, oy2 = offsets_rss.get(l, (6, 4))
        ax2.annotate(LANG_BADGE[l], (s["avg_peak_rss_mb"], s["gm_warm_slowdown"]),
                     textcoords="offset points", xytext=(ox2, oy2), fontsize=8.5,
                     color="#5B21B6" if is_vs else "#111827",
                     fontweight="bold" if is_vs else "normal")

    ax1.set_xscale("log"); ax1.set_yscale("log"); ax1.set_xlim(6, 180000); ax1.set_ylim(1.0, 90)
    ax1.set_xlabel("Total 5-Domain Clean Build Time (ms, log; 10ms = script/0ms)", fontsize=9)
    ax1.set_ylabel("5-Domain GM Warm Slowdown (log)", fontsize=9)
    ax1.set_title("Build Time vs. Execution Efficiency", fontsize=10.5, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.35)

    ax2.set_xscale("log"); ax2.set_yscale("log"); ax2.set_xlim(6.5, 95); ax2.set_ylim(1.0, 90)
    ax2.set_xlabel("Average Peak Working Set RSS (MB, log)", fontsize=9)
    ax2.set_ylabel("5-Domain GM Warm Slowdown (log)", fontsize=9)
    ax2.set_title("Peak Memory vs. Execution Efficiency", fontsize=10.5, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    fig.savefig(VIZ_DIR / "fig3_build_memory_tradeoffs.png", dpi=220)
    fig.savefig(VIZ_DIR / "fig3_build_memory_tradeoffs.svg")
    plt.close(fig)
    print("Generated publication figures in", VIZ_DIR)


def main() -> None:
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    html_path = VIZ_DIR / "benchmark_race.html"
    html_path.write_text(build_html(data), encoding="utf-8")
    print("Generated interactive race visualizer:", html_path)
    build_publication_figures(data)


if __name__ == "__main__":
    main()
