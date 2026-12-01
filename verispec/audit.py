"""Human Audit Card generator for VeriSpec programs."""

from __future__ import annotations

import json
from pathlib import Path

from .ast_nodes import Program
from .checker import Diagnostic, FnMetrics


def build_audit_report(
    program: Program,
    source_path: str,
    metrics: dict[str, FnMetrics],
    diagnostics: list[Diagnostic],
) -> tuple[str, dict[str, object]]:
    """Return (markdown_audit_card, structured_json_dict)."""
    fn_list = list(metrics.values())
    total_fns = len(fn_list)
    pure_fns = sum(1 for m in fn_list if m.declared_effects == ["pure"])
    contracted_fns = sum(1 for m in fn_list if (m.requires_count + m.ensures_count) > 0)
    total_unchecked = sum(m.unchecked_blocks for m in fn_list)
    wm_exceeded = [m.name for m in fn_list if m.mutable_vars > 7]
    side_effect_fns = [m.name for m in fn_list if m.declared_effects != ["pure"]]
    max_mutable = max((m.mutable_vars for m in fn_list), default=0)
    max_cc = max((m.cyclomatic_complexity for m in fn_list), default=1)
    avg_mutable = round(sum(m.mutable_vars for m in fn_list) / total_fns, 2) if total_fns else 0.0

    # Functions needing prioritized human review:
    # Any function with unchecked blocks, external I/O, parallelism, or WM load > 7
    focus_items: list[dict[str, object]] = []
    for m in fn_list:
        reasons: list[str] = []
        if m.unchecked_blocks > 0:
            reasons.append(f"{m.unchecked_blocks} unchecked block(s)")
        if "io" in m.declared_effects or "fs_read" in m.declared_effects:
            reasons.append("external I/O surface")
        if "parallel" in m.declared_effects:
            reasons.append("multi-threaded parallel_for")
        if m.mutable_vars > 7:
            reasons.append(f"mutable vars={m.mutable_vars} (>7 WM bound)")
        if m.domain == "audit" and m.name != "main" and (m.requires_count + m.ensures_count) == 0:
            reasons.append("audit function missing contracts")
        if reasons:
            focus_items.append({"function": m.name, "domain": m.domain, "reasons": reasons})

    non_main = [m for m in fn_list if m.name != "main"]
    contract_coverage = (
        round(sum(1 for m in non_main if (m.requires_count + m.ensures_count) > 0) / len(non_main), 3)
        if non_main
        else 1.0
    )

    summary_json: dict[str, object] = {
        "module": program.module_name,
        "source": source_path,
        "total_functions": total_fns,
        "pure_functions": pure_fns,
        "side_effect_functions": len(side_effect_fns),
        "contracted_functions": contracted_fns,
        "non_main_contract_coverage": contract_coverage,
        "total_unchecked_blocks": total_unchecked,
        "max_mutable_locals": max_mutable,
        "avg_mutable_locals": avg_mutable,
        "max_cyclomatic_complexity": max_cc,
        "wm_bound_exceeded_functions": wm_exceeded,
        "human_review_focus_count": len(focus_items),
        "human_review_focus": focus_items,
        "warnings": [d.to_dict() for d in diagnostics if d.severity == "warning"],
        "functions": [
            {
                "name": m.name,
                "domain": m.domain,
                "declared_effects": m.declared_effects,
                "requires": m.requires_count,
                "ensures": m.ensures_count,
                "mutable_vars": m.mutable_vars,
                "immutable_vars": m.immutable_vars,
                "cyclomatic_complexity": m.cyclomatic_complexity,
                "unchecked_blocks": m.unchecked_blocks,
                "parallel_loops": m.parallel_loops,
            }
            for m in fn_list
        ],
    }

    lines = [
        f"# Human Audit Card — Module `{program.module_name}`",
        "",
        f"- **Source:** `{Path(source_path).name}`",
        f"- **Functions:** `{total_fns}` total (`{pure_fns}` pure, `{len(side_effect_fns)}` effectful)",
        f"- **Contract Coverage (non-main):** `{contract_coverage * 100:.1f}%`",
        f"- **Unchecked Escape Blocks:** `{total_unchecked}`",
        f"- **Working-Memory Mutable State Peak:** `{max_mutable}` (threshold `<= 7`, Crichton et al., 2021)",
        "",
        "## Function Verification Surface",
        "",
        "| Function | `@domain` | Declared Effects | Contracts (`req`/`ens`) | Mutable Vars | Cyclomatic | `unchecked` |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for m in fn_list:
        eff_str = ", ".join(m.declared_effects)
        wm_flag = " (!)" if m.mutable_vars > 7 else ""
        lines.append(
            f"| `{m.name}` | `{m.domain}` | `[{eff_str}]` | `{m.requires_count}/{m.ensures_count}` | `{m.mutable_vars}{wm_flag}` | `{m.cyclomatic_complexity}` | `{m.unchecked_blocks}` |"
        )

    lines.extend(["", "## Prioritized Human Review Focus", ""])
    if not focus_items:
        lines.append("- None. All functions are pure, statically checked, and within the working-memory threshold.")
    else:
        for item in focus_items:
            r_str = "; ".join(item["reasons"])  # type: ignore[arg-type]
            lines.append(f"- **`{item['function']}`** (`@domain({item['domain']})`): {r_str}")

    return "\n".join(lines) + "\n", summary_json


def write_audit_artifacts(
    program: Program,
    source_path: str,
    metrics: dict[str, FnMetrics],
    diagnostics: list[Diagnostic],
    md_out: Path,
) -> dict[str, object]:
    md_text, data = build_audit_report(program, source_path, metrics, diagnostics)
    md_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.write_text(md_text, encoding="utf-8")
    json_out = md_out.with_suffix(".json")
    json_out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data
