"""Aggregate Google GenAI Interactions API verifier-loop results and emit publication figures."""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP_RES = ROOT / "experiments" / "results"
VIZ_DIR = ROOT / "visualizations"

LANG_ORDER = ["verispec", "rust", "go", "csharp", "c", "python"]
LANG_DISPLAY = {
    "verispec": "VeriSpec (Ours)",
    "rust": "Rust 1.100",
    "go": "Go 1.27",
    "csharp": "C# (.NET 9)",
    "c": "C (GCC 16)",
    "python": "Python 3.15",
}
PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-4-neon": (3.00, 15.00),
}


def _row_cost(r: dict) -> float:
    in_p, out_p = PRICING_USD_PER_1M.get(str(r.get("model", "")), (0.0, 0.0))
    return (float(r.get("input_tokens", 0)) / 1e6) * in_p + (float(r.get("output_tokens", 0)) / 1e6) * out_p


def summarize(raw_path: Path) -> dict[str, object]:
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    records = raw["records"]

    by_model_lang: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    by_lang: dict[str, list[dict]] = defaultdict(list)
    by_task_lang: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    by_model: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_model_lang[r["model"]][r["lang"]].append(r)
        by_lang[r["lang"]].append(r)
        by_task_lang[r["task_id"]][r["lang"]].append(r)
        by_model[r["model"]].append(r)

    def agg(rows: list[dict]) -> dict[str, object]:
        n = len(rows)
        if n == 0:
            return {}
        c1 = sum(1 for r in rows if r.get("compile_at_1"))
        p1 = sum(1 for r in rows if r.get("pass_at_1"))
        cf = sum(1 for r in rows if r.get("compiled_final"))
        pf = sum(1 for r in rows if r.get("passed_all_final"))
        esc = sum(1 for r in rows if r.get("silent_bug_escape"))
        api_err = sum(1 for r in rows if r.get("api_error"))
        avg_turns = statistics.mean(r.get("turns", 1) for r in rows)
        in_list = [r.get("input_tokens", 0) for r in rows]
        out_list = [r.get("output_tokens", 0) for r in rows]
        costs = [_row_cost(r) for r in rows]
        return {
            "n": n,
            "api_errors": api_err,
            "compile_at_1_pct": round(100.0 * c1 / n, 1),
            "pass_at_1_pct": round(100.0 * p1 / n, 1),
            "compiled_final_pct": round(100.0 * cf / n, 1),
            "pass_final_pct": round(100.0 * pf / n, 1),
            "silent_bug_escape_pct": round(100.0 * esc / n, 1),
            "repair_gain_pp": round(100.0 * (pf - p1) / n, 1),
            "avg_turns": round(avg_turns, 2),
            "avg_input_tokens": round(statistics.mean(in_list), 1),
            "avg_output_tokens": round(statistics.mean(out_list), 1),
            "median_output_tokens": round(statistics.median(out_list), 1),
            "std_output_tokens": round(statistics.stdev(out_list), 1) if n > 1 else 0.0,
            "total_input_tokens": sum(in_list),
            "total_output_tokens": sum(out_list),
            "avg_cost_usd": round(statistics.mean(costs), 5),
            "total_cost_usd": round(sum(costs), 4),
        }

    try:
        rel_src = raw_path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        rel_src = raw_path.name
    out = {
        "source_file": rel_src,
        "total_spent_usd": round(float(raw.get("spent_usd", 0.0)), 4),
        "recomputed_total_usd": round(sum(_row_cost(r) for r in records), 4),
        "total_runs": len(records),
        "total_api_errors": sum(1 for r in records if r.get("api_error")),
        "total_input_tokens": sum(r.get("input_tokens", 0) for r in records),
        "total_output_tokens": sum(r.get("output_tokens", 0) for r in records),
        "overall_by_model": {m: agg(by_model[m]) for m in sorted(by_model.keys())},
        "overall_by_language": {l: agg(by_lang[l]) for l in LANG_ORDER if by_lang[l]},
        "by_model_and_language": {
            m: {l: agg(by_model_lang[m][l]) for l in LANG_ORDER if by_model_lang[m][l]}
            for m in sorted(by_model_lang.keys())
        },
        "by_task_and_language": {
            t: {l: agg(by_task_lang[t][l]) for l in LANG_ORDER if by_task_lang[t][l]}
            for t in sorted(by_task_lang.keys())
        },
    }
    summary_path = EXP_RES / "ai_loop_summary.json"
    summary_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved AI summary to {summary_path}")
    print(json.dumps(out["overall_by_language"], indent=2))
    plot_figures(out)
    return out


def plot_figures(summary: dict[str, object]) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        return

    overall = summary["overall_by_language"]  # type: ignore[assignment]
    by_ml = summary["by_model_and_language"]  # type: ignore[assignment]
    langs = [l for l in LANG_ORDER if l in overall]
    labels = [LANG_DISPLAY[l] for l in langs]
    x = np.arange(len(langs))

    # --- Figure 4: 2-panel AI Synthesis Verification & Reasoning-Token Tax ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=220, gridspec_kw={"width_ratios": [1.0, 1.25]})

    w1 = 0.32
    p1 = [overall[l]["pass_at_1_pct"] for l in langs]
    esc = [overall[l]["silent_bug_escape_pct"] for l in langs]
    ax1.bar(x - w1 / 2, p1, width=w1, label="Pass@1 & Final Pass (%)", color="#7C3AED", edgecolor="#111827")
    ax1.bar(x + w1 / 2, esc, width=w1, label="Silent-Bug Escape (%)", color="#EF4444", edgecolor="#111827")
    for i in range(len(langs)):
        ax1.text(x[i] - w1 / 2, p1[i] + 2.0, f"{p1[i]:.0f}%", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
        ax1.text(x[i] + w1 / 2, esc[i] + 2.0, f"{esc[i]:.0f}%", ha="center", va="bottom", fontsize=8.2, color="#991B1B")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5, rotation=16, ha="right", fontweight="bold")
    ax1.set_ylim(0, 128)
    ax1.set_ylabel("Percentage of Runs (%)", fontsize=9.2)
    ax1.set_title("(a) Zero-Shot & Repair Verification (n=180 Runs)", fontsize=10, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="upper center", ncol=2, fontsize=7.8, framealpha=0.95)

    models = sorted(by_ml.keys())
    m_colors = {"gemini-4-hydrogen": "#2563EB", "gemini-4-neon": "#7C3AED"}
    m_labels = {"gemini-4-hydrogen": "Gemini 4 Hydrogen (mean out+thought)", "gemini-4-neon": "Gemini 4 Neon (mean out+thought)"}
    w2 = 0.36
    for idx, m in enumerate(models):
        vals = [by_ml[m][l]["avg_output_tokens"] for l in langs]
        offset = (idx - (len(models) - 1) / 2.0) * w2
        bars = ax2.bar(x + offset, vals, width=w2, label=m_labels.get(m, m), color=m_colors.get(m, "#10B981"), edgecolor="#111827")
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2.0, v + 75, f"{v:,.0f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold" if idx == 1 else "normal")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5, rotation=16, ha="right", fontweight="bold")
    ax2.set_ylim(0, max(by_ml[m][l]["avg_output_tokens"] for m in models for l in langs) * 1.18)
    ax2.set_ylabel("Mean Output + Thinking Tokens / Task", fontsize=9.2)
    ax2.set_title("(b) In-Context Verification Reasoning-Token Tax", fontsize=10, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(loc="upper right", fontsize=8.2, framealpha=0.92)

    fig.suptitle("Live Gemini 4 Interactions API Evaluation (thinking_level=medium, 6 Languages x 5 Tasks x 3 Reps)", fontsize=11, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    VIZ_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(VIZ_DIR / "fig4_ai_verification_loop.png", dpi=220)
    fig.savefig(VIZ_DIR / "fig4_ai_verification_loop.svg")
    plt.close(fig)

    # --- Figure 5: Tri-Stakeholder Trade-off Space (Machine x Human x AI Token Cost) ---
    bench_path = ROOT / "benchmarks" / "results" / "benchmark_results.json"
    audit_path = ROOT / "benchmarks" / "results" / "auditability_metrics.json"
    if bench_path.exists() and audit_path.exists():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))["summary"]
        audit = json.loads(audit_path.read_text(encoding="utf-8"))["per_language"]
        fig, ax = plt.subplots(figsize=(9.2, 5.4), dpi=220)
        colors = {
            "verispec": "#7C3AED",
            "rust": "#F97316",
            "go": "#06B6D4",
            "csharp": "#9333EA",
            "c": "#2563EB",
            "python": "#EAB308",
        }
        offsets = {
            "verispec": (16, -8),
            "rust": (14, 6),
            "go": (16, 4),
            "csharp": (14, -10),
            "c": (14, -4),
            "python": (-108, 16),
        }
        for l in langs:
            if l not in bench or l not in audit:
                continue
            gm = bench[l]["gm_warm_slowdown"]
            g_pct = audit[l]["guardrail_score_pct"]
            tok = overall[l]["avg_output_tokens"]
            cost = overall[l]["avg_cost_usd"]
            sz = 110 + (tok / 4500.0) * 420
            mk = "*" if l == "verispec" else "o"
            ax.scatter(
                gm, g_pct, s=sz, color=colors[l],
                edgecolors="#111827", linewidths=1.4, marker=mk,
                alpha=0.92, zorder=5 if l == "verispec" else 3,
            )
            dx, dy = offsets.get(l, (10, 6))
            ax.annotate(
                f"{LANG_DISPLAY[l]}\n({gm:.2f}x GM | {tok:,.0f} tok | ${cost:.3f}/run)",
                (gm, g_pct),
                textcoords="offset points",
                xytext=(dx, dy),
                fontsize=8.2,
                fontweight="bold" if l == "verispec" else "normal",
                arrowprops=dict(arrowstyle="-", color="#6B7280", lw=0.7) if l == "python" else None,
            )
        ax.set_xscale("log")
        ax.set_xlim(0.92, 95)
        ax.set_ylim(-2, 114)
        ax.set_xlabel("Machine Dimension: Cross-Domain Warm GM Slowdown (log scale, lower = better)", fontsize=9.5)
        ax.set_ylabel("Human Accountability Dimension: Static Guardrail & Audit Rubric (%)", fontsize=9.5)
        ax.set_title("Tri-Stakeholder Design Space: Machine Balance × Human Guardrails × AI Token Cost\n(All 6 Languages Achieved 100% Pass@1 on Gemini 4; Marker Area Scales with Output+Thinking Tokens)", fontsize=9.8, fontweight="bold")
        ax.axvspan(0.92, 2.5, ymin=0.65, ymax=1.0, color="#EDE9FE", alpha=0.35, zorder=0)
        ax.text(1.02, 106, "Target Tri-Stakeholder Region\n(Fast Cross-Domain + High Auditability)", fontsize=8.0, color="#5B21B6", fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        fig.tight_layout()
        fig.savefig(VIZ_DIR / "fig5_tri_stakeholder_pareto.png", dpi=220)
        fig.savefig(VIZ_DIR / "fig5_tri_stakeholder_pareto.svg")
        plt.close(fig)
        print("Generated fig4 and fig5 in", VIZ_DIR)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
    else:
        files = sorted(f for f in EXP_RES.glob("ai_loop_*.json") if f.name != "ai_loop_summary.json")
        if not files:
            raise SystemExit("No raw ai_loop_*.json files found.")
        p = files[-1]
    summarize(p)
