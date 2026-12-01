"""Compute static source complexity, token footprint, and Human Auditability surface across all 12 languages."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS_DIR = ROOT / "benchmarks" / "langs"
AUDIT_DIR = ROOT / "benchmarks" / "audits"
RESULTS_DIR = ROOT / "benchmarks" / "results"

DOMAINS = ["d1_compute", "d2_data", "d3_io", "d4_concurrent", "d5_audit"]
LANGUAGES = ["c", "cpp", "rust", "zig", "verispec", "csharp", "go", "swift", "java", "node", "bun", "python"]
JAVA_CLASS = {
    "d1_compute": "D1Compute", "d2_data": "D2Data", "d3_io": "D3Io",
    "d4_concurrent": "D4Concurrent", "d5_audit": "D5Audit",
}

# Objective, specification-verified language guardrail checklist (1 = native compile-time guarantee, 0.5 = partial/opt-in, 0 = absent)
GUARDRAIL_RUBRIC: dict[str, dict[str, float]] = {
    "c":        {"type_safety": 0.5, "memory_safety": 0.0, "race_freedom": 0.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.0, "audit_manifest": 0.0},
    "cpp":      {"type_safety": 0.5, "memory_safety": 0.0, "race_freedom": 0.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.0, "audit_manifest": 0.0},
    "rust":     {"type_safety": 1.0, "memory_safety": 1.0, "race_freedom": 1.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 1.0, "audit_manifest": 0.0},
    "zig":      {"type_safety": 1.0, "memory_safety": 0.5, "race_freedom": 0.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 1.0, "audit_manifest": 0.0},
    "verispec": {"type_safety": 1.0, "memory_safety": 1.0, "race_freedom": 1.0, "effect_system": 1.0, "contracts": 1.0, "no_implicit_num": 1.0, "audit_manifest": 1.0},
    "csharp":   {"type_safety": 1.0, "memory_safety": 1.0, "race_freedom": 0.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.5, "audit_manifest": 0.0},
    "go":       {"type_safety": 1.0, "memory_safety": 1.0, "race_freedom": 0.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 1.0, "audit_manifest": 0.0},
    "swift":    {"type_safety": 1.0, "memory_safety": 1.0, "race_freedom": 0.5, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 1.0, "audit_manifest": 0.0},
    "java":     {"type_safety": 1.0, "memory_safety": 1.0, "race_freedom": 0.0, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.5, "audit_manifest": 0.0},
    "node":     {"type_safety": 0.0, "memory_safety": 1.0, "race_freedom": 0.5, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.0, "audit_manifest": 0.0},
    "bun":      {"type_safety": 0.0, "memory_safety": 1.0, "race_freedom": 0.5, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.0, "audit_manifest": 0.0},
    "python":   {"type_safety": 0.0, "memory_safety": 1.0, "race_freedom": 0.5, "effect_system": 0.0, "contracts": 0.0, "no_implicit_num": 0.0, "audit_manifest": 0.0},
}


def source_path(lang: str, domain: str) -> Path:
    if lang == "c": return LANGS_DIR / "c" / f"{domain}.c"
    if lang == "cpp": return LANGS_DIR / "cpp" / f"{domain}.cpp"
    if lang == "rust": return LANGS_DIR / "rust" / f"{domain}.rs"
    if lang == "zig": return LANGS_DIR / "zig" / f"{domain}.zig"
    if lang == "verispec": return LANGS_DIR / "verispec" / f"{domain}.vs"
    if lang == "csharp": return LANGS_DIR / "csharp" / domain / "Program.cs"
    if lang == "go": return LANGS_DIR / "go" / f"{domain}.go"
    if lang == "swift": return LANGS_DIR / "swift" / f"{domain}.swift"
    if lang == "java": return LANGS_DIR / "java" / f"{JAVA_CLASS[domain]}.java"
    if lang in ("node", "bun"): return LANGS_DIR / "js" / f"{domain}.mjs"
    if lang == "python": return LANGS_DIR / "python" / f"{domain}.py"
    raise ValueError(lang)


TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?|[^\sA-Za-z0-9_]")
BRANCH_RE = re.compile(r"\b(if|else\s+if|elif|while|for|parallel_for|switch|match|case|\?\?)\b|&&|\|\|")


def analyze_file(path: Path) -> dict[str, int]:
    text = path.read_text(encoding="utf-8")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith(("//", "#", "/*", "*"))]
    tokens = TOKEN_RE.findall("\n".join(lines))
    branches = len(BRANCH_RE.findall("\n".join(lines)))
    return {
        "sloc": len(lines),
        "chars": len(text),
        "approx_tokens": len(tokens),
        "branch_points": branches,
    }


def main() -> None:
    out: dict[str, object] = {"per_language": {}, "verispec_audits": {}}
    per_lang: dict[str, object] = {}

    for lang in LANGUAGES:
        doms: dict[str, dict[str, int]] = {}
        for d in DOMAINS:
            doms[d] = analyze_file(source_path(lang, d))
        rubric = GUARDRAIL_RUBRIC[lang]
        g_score = round(sum(rubric.values()) / len(rubric) * 100.0, 1)
        per_lang[lang] = {
            "total_sloc": sum(v["sloc"] for v in doms.values()),
            "total_approx_tokens": sum(v["approx_tokens"] for v in doms.values()),
            "total_branch_points": sum(v["branch_points"] for v in doms.values()),
            "guardrail_rubric": rubric,
            "guardrail_score_pct": g_score,
            "domains": doms,
        }

    vs_audits: dict[str, object] = {}
    for d in DOMAINS:
        jp = AUDIT_DIR / f"{d}.audit.json"
        if jp.exists():
            vs_audits[d] = json.loads(jp.read_text(encoding="utf-8"))

    out["per_language"] = per_lang
    out["verispec_audits"] = vs_audits
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / "auditability_metrics.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Saved static auditability metrics to", out_path)


if __name__ == "__main__":
    main()
