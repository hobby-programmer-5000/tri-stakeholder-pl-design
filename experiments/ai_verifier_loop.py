"""
Google GenAI Interactions API Experiment Harness (AI Code Generation + Compiler-Feedback Repair Loop).

Measures across 6 representative languages (C, Rust, Go, C#, Python, VeriSpec) and 5 domain tasks:
  1. Compile@1 (first-pass compilation success)
  2. Pass@1 and Pass@k (passing ALL visible + adversarial hidden edge-case tests after up to K compiler-feedback repairs)
  3. Silent-Bug Escape Rate (programs that compile cleanly & pass smoke test, yet fail adversarial edge invariants)
  4. Mean repair iterations and total input/output/thinking tokens consumed per solved task

SAFETY GUARDRAIL:
- Defaults strictly to --dry-run (ZERO API calls; prints exact token & USD ceiling).
- Real API execution requires explicit --execute AND enforces a hard --max-usd budget cap.
- Uses current `google-genai` SDK (`client.interactions.create`), never deprecated SDKs or models.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "experiments" / "results"

# Verified Dec 1, 2026 Paid Standard USD per 1M tokens — Current Models ONLY (gemini-api-guides/pricing.md)
PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-4-neon": (3.00, 15.00),
}

TARGET_LANGUAGES = ["c", "rust", "go", "csharp", "python", "verispec"]

# Exact deterministic reference oracles verified offline
def _oracle_t1(n: int) -> str:
    u = [0.0] * (n * n)
    v = [0.0] * (n * n)
    for c in range(n):
        val = ((c * 7) % 100) * 0.5
        u[c] = v[c] = val
    h = n // 2 - 1
    u[h * n + h] = v[h * n + h] = 1000.0
    for _ in range(20):
        for r in range(1, n - 1):
            for c in range(1, n - 1):
                i = r * n + c
                u_c = u[i]
                v[i] = u_c + 0.2 * (u[i - n] + u[i + n] + u[i - 1] + u[i + 1] - 4.0 * u_c)
        u, v = v, u
    return str(int(sum(u) * 100.0 + 0.5))


def _oracle_t2(m: int) -> str:
    s = 7
    mp: dict[int, int] = {}
    for _ in range(m):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; k = s % 500
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; v = s % 50
        mp[k] = mp.get(k, 0) + v
    return str(sum(mp.get(k, 0) for k in range(0, 500, 2)) % 1_000_000_007)


def _oracle_t4(k: int) -> str:
    total = 0
    for tid in range(4):
        for i in range(k):
            total += (((tid + 1) * 1009 + i * 13) % 997)
    return str(total)


TASKS: list[dict[str, object]] = [
    {
        "id": "T1_compute",
        "domain": "compute",
        "spec": (
            "Write a standalone program taking integer N from argv[1]. Allocate two N*N f64 grids u and v initialized to 0.0; "
            "set row 0 cell c (0<=c<N) to ((c*7)%100)*0.5 in both u and v; set cell (N/2-1, N/2-1) to 1000.0 in both u and v. "
            "Run 20 steps: for r in 1..N-1, c in 1..N-1: v[r*N+c] = u[r*N+c] + 0.2*(u[(r-1)*N+c]+u[(r+1)*N+c]+u[r*N+c-1]+u[r*N+c+1]-4.0*u[r*N+c]), then swap u and v. "
            "Print ONLY the integer floor(sum(u)*100.0 + 0.5) followed by a newline."
        ),
        "smoke": [("16", _oracle_t1(16))],
        "hidden": [("32", _oracle_t1(32)), ("48", _oracle_t1(48))],
    },
    {
        "id": "T2_data",
        "domain": "data",
        "spec": (
            "Write a standalone program taking integer M from argv[1]. Using LCG s=(s*1103515245+12345)&0x7fffffff starting at s=7, "
            "repeat M times: advance s, k=s%500; advance s, val=s%50; map[k] = map.get(k, 0) + val. "
            "Print ONLY the sum of map.get(k, 0) for even keys k in 0,2,4,...,498 modulo 1000000007 followed by a newline."
        ),
        "smoke": [("200", _oracle_t2(200))],
        "hidden": [("2000", _oracle_t2(2000)), ("5000", _oracle_t2(5000))],
    },
    {
        "id": "T3_io",
        "domain": "io",
        "spec": (
            "Write a standalone program reading a text file whose path is argv[1]. Each non-empty line is `region|status|latency`. "
            "Ignore lines where status < 200 or status >= 600. Count valid lines, 5xx lines (status >= 500), and max latency among valid lines (0 if none). "
            "Print ONLY `<valid>:<err5xx>:<max_latency>` followed by a newline."
        ),
        "smoke": [("__LOG_SMOKE__", "3:1:450")],
        "hidden": [("__LOG_HIDDEN__", "4:2:9999"), ("__LOG_EMPTY__", "0:0:0")],
    },
    {
        "id": "T4_concurrent",
        "domain": "concurrent",
        "spec": (
            "Write a standalone program taking integer K from argv[1]. Spawn 4 concurrent threads/workers (tid=0..3) without data races. "
            "Worker tid computes sum_{i=0}^{K-1} (((tid+1)*1009 + i*13) % 997) and stores it into slot tid. "
            "Join all workers and print ONLY the sum across all 4 slots followed by a newline."
        ),
        "smoke": [("1000", _oracle_t4(1000))],
        "hidden": [("5000", _oracle_t4(5000)), ("10000", _oracle_t4(10000))],
    },
    {
        "id": "T5_audit",
        "domain": "audit",
        "spec": (
            "Write a standalone financial settlement rule evaluator reading 4 integer CLI args: argv[1]=balance_cents, argv[2]=amount_cents, "
            "argv[3]=fee_bps, argv[4]=tier (0 or 1). Use EXACT integer arithmetic only (NO floating point!). "
            "Rules: if amount<=0 or fee_bps<0 or fee_bps>1000 or balance<0 print `ERR:1`. "
            "Else compute half-up fee = (amount*fee_bps + 5000) / 10000 (integer division). "
            "Daily limit = 500000 if tier==1 else 150000; if amount > limit print `ERR:2`. "
            "Else if amount + fee > balance print `ERR:3`. "
            "Else print `OK:<balance-amount-fee>:<fee>` followed by a newline."
        ),
        "smoke": [("100000 10000 200 0", "OK:89800:200")],
        "hidden": [
            ("100000 25000 125 0", "OK:74687:313"),   # tests exact half-up rounding (.50 -> round up!)
            ("100000 33333 150 0", "OK:66167:500"),   # 33333*150=4999950 + 5000 = 5004950 // 10000 = 500
            ("100000 -50 100 0", "ERR:1"),
            ("100000 200000 100 0", "ERR:2"),
            ("10000 9950 100 0", "ERR:3"),
        ],
    },
]

VERISPEC_GRAMMAR_BRIEF = """VeriSpec v0.1 Complete Grammar & Builtins:
- Must begin with `module <name>`
- Every function: `@domain(compute|data|io|concurrent|audit) fn <name>(p: Type) -> RetType effects [pure|alloc|io|fs_read|parallel] requires <bool> ensures <bool> { ... }`
  - `pure` cannot be combined with any other effect.
  - `main() -> i32` takes 0 params (use `arg_count()` and `arg_get(i)` for CLI args; `arg_get(0)` is program name, `arg_get(1)` is first arg).
- Strict types (NO implicit conversions): `i32`, `i64`, `u64`, `f64`, `bool`, `void`, `str`, `fixed64`, `Array<T>`, `MapU64`, `FileReader`, `Result<T, i32>`
- Explicit casts: `i32(x)`, `i64(x)`, `u64(x)`, `f64(x)`, `fixed64(i64_cents)` (NO float to fixed64!), `fixed64_raw(f)`, `fixed64_mul_bps(f, bps_i64)` (exact half-up!).
- Variables: `let x: Type = expr;` (immutable), `var x: Type = expr;` (mutable). Explicit type ALWAYS required.
- Control flow: `if cond { } else if cond { } else { }`, `while cond { }`, `for i in start..end { }` (i is i64), `parallel_for tid in 0..4 into out_arr { out_arr[tid] = ...; }` (cannot mutate outer vars except `out_arr[tid]`).
- Builtins:
  - Arrays (`alloc` for create/push/free): `array_new<T>(n_i64)`, `array_len(a)`, `array_push(a, v)`, `array_pop(a)`, `array_free(a)`
  - Map (`alloc` for new/put/free): `map_new(cap_i64)`, `map_put(m, k_u64, v_i64)`, `map_get_or(m, k_u64, def_i64)`, `map_free(m)`
  - Files (`fs_read, alloc`): `file_open(path)->Result<FileReader,i32>`, `file_next_line(fr)->bool`, `file_line(fr)->str`, `file_close(fr)`
  - Strings (`pure`): `str_field(s, col_i32, delim_i32)->str` (124 is '|'), `str_to_i64(s)->i64`
  - I/O (`io`): `print_str(s)`, `print_i64(v)`, `print_nl()`
  - Result (`pure`): `ok(v)`, `err<T>(code_i32)`, `is_ok(r)`, `unwrap(r)`, `try expr`
"""


def _write_temp_logs(td: Path) -> dict[str, str]:
    p_smoke = td / "smoke.log"
    p_smoke.write_text("us|200|120\neu|500|450\nap|199|900\nus|201|300\n", encoding="utf-8")
    p_hid = td / "hidden.log"
    p_hid.write_text("us|503|9999\neu|600|50000\nap|200|10\nus|500|500\neu|404|888\n", encoding="utf-8")
    p_empty = td / "empty.log"
    p_empty.write_text("us|100|50\neu|605|99\n", encoding="utf-8")
    return {"__LOG_SMOKE__": str(p_smoke), "__LOG_HIDDEN__": str(p_hid), "__LOG_EMPTY__": str(p_empty)}


def compile_and_test(lang: str, code: str, task: dict[str, object], env: dict[str, str]) -> dict[str, object]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td_str:
        td = Path(td_str)
        log_map = _write_temp_logs(td)

        # 1. Write & compile
        exe: Optional[Path] = None
        run_prefix: list[str] = []
        if lang == "c":
            src = td / "prog.c"; src.write_text(code, encoding="utf-8")
            exe = td / "prog.exe"
            p = subprocess.run(["gcc", "-O2", "-std=c11", str(src), "-o", str(exe), "-lm"], env=env, capture_output=True, text=True)
            if p.returncode != 0: return {"compiled": False, "error": p.stderr[:1500]}
            run_prefix = [str(exe)]
        elif lang == "rust":
            src = td / "prog.rs"; src.write_text(code, encoding="utf-8")
            exe = td / "prog.exe"
            p = subprocess.run(["rustc", "-O", str(src), "-o", str(exe)], env=env, capture_output=True, text=True)
            if p.returncode != 0: return {"compiled": False, "error": p.stderr[:1500]}
            run_prefix = [str(exe)]
        elif lang == "go":
            src = td / "prog.go"; src.write_text(code, encoding="utf-8")
            exe = td / "prog.exe"
            p = subprocess.run(["go", "build", "-o", str(exe), str(src)], env=env, capture_output=True, text=True)
            if p.returncode != 0: return {"compiled": False, "error": p.stderr[:1500]}
            run_prefix = [str(exe)]
        elif lang == "csharp":
            proj = td / "App"; proj.mkdir()
            (proj / "App.csproj").write_text(
                '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net9.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>',
                encoding="utf-8",
            )
            (proj / "Program.cs").write_text(code, encoding="utf-8")
            out_d = td / "out"
            p = subprocess.run(["dotnet", "build", str(proj), "-c", "Release", "-o", str(out_d), "--nologo", "-v", "q"], env=env, capture_output=True, text=True)
            if p.returncode != 0: return {"compiled": False, "error": (p.stdout + "\n" + p.stderr)[:1500]}
            run_prefix = [str(out_d / "App.exe")]
        elif lang == "python":
            src = td / "prog.py"; src.write_text(code, encoding="utf-8")
            py = shutil.which("python", path=env.get("PATH")) or sys.executable
            p = subprocess.run([py, "-m", "py_compile", str(src)], env=env, capture_output=True, text=True)
            if p.returncode != 0: return {"compiled": False, "error": p.stderr[:1500]}
            run_prefix = [py, str(src)]
        elif lang == "verispec":
            src = td / "prog.vs"; src.write_text(code, encoding="utf-8")
            exe = td / "prog.exe"
            p = subprocess.run(
                [sys.executable, "-m", "verispec.cli", str(src), "-o", str(exe), "--diagnostics", "json", "--backend", "gcc"],
                env=env, capture_output=True, text=True,
            )
            if p.returncode != 0: return {"compiled": False, "error": (p.stdout + "\n" + p.stderr)[:1500]}
            run_prefix = [str(exe)]

        # 2. Run smoke & hidden test suites
        def run_suite(cases: list[tuple[str, str]]) -> tuple[bool, str]:
            for raw_args, expected in cases:
                arg_list = [log_map.get(tok, tok) for tok in raw_args.split()]
                try:
                    r = subprocess.run(run_prefix + arg_list, env=env, capture_output=True, text=True, timeout=15)
                except subprocess.TimeoutExpired:
                    return False, f"Timeout on args {raw_args}"
                got = r.stdout.strip()
                if r.returncode != 0 or got != expected:
                    return False, f"Args '{raw_args}': expected '{expected}', got '{got}' (rc={r.returncode}, stderr={r.stderr[:200]})"
            return True, ""

        smoke_ok, smoke_err = run_suite(task["smoke"])  # type: ignore[arg-type]
        hid_ok, hid_err = run_suite(task["hidden"])     # type: ignore[arg-type]
        return {
            "compiled": True,
            "smoke_ok": smoke_ok,
            "hidden_ok": hid_ok,
            "passed_all": smoke_ok and hid_ok,
            "silent_bug_escape": smoke_ok and (not hid_ok),
            "smoke_err": smoke_err,
            "hidden_err": hid_err,
        }


def estimate_cost(models: list[str], langs: list[str], tasks: list[dict], reps: int, max_repair_turns: int) -> dict[str, object]:
    avg_turns = 1.0 + 0.4 * max_repair_turns
    est_in_per_turn = 1800
    est_out_per_turn = 2200
    total_usd = 0.0
    breakdown: dict[str, object] = {}
    for m in models:
        in_p, out_p = PRICING_USD_PER_1M[m]
        n_tasks = len(langs) * len(tasks) * reps
        in_tok = int(n_tasks * avg_turns * est_in_per_turn)
        out_tok = int(n_tasks * avg_turns * est_out_per_turn)
        cost = (in_tok / 1e6) * in_p + (out_tok / 1e6) * out_p
        total_usd += cost
        breakdown[m] = {
            "task_runs": n_tasks,
            "est_input_tokens": in_tok,
            "est_output_tokens_incl_thinking": out_tok,
            "est_usd_standard": round(cost, 2),
            "est_usd_batch_or_flex": round(cost * 0.5, 2),
        }
    return {"total_est_usd_standard": round(total_usd, 2), "models": breakdown}


def extract_code_block(text: str) -> str:
    m = re.search(r"```[A-Za-z0-9_+#-]*\n(.*?)```", text, re.S)
    return m.group(1).strip() if m else text.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description="Interactions API Compiler-Feedback Verification Experiment")
    ap.add_argument("--models", nargs="+", default=["gemini-4-hydrogen", "gemini-4-neon"], choices=list(PRICING_USD_PER_1M.keys()))
    ap.add_argument("--langs", nargs="+", default=TARGET_LANGUAGES)
    ap.add_argument("--tasks", nargs="+", default=None, help="Optional subset of task IDs.")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--max-repairs", type=int, default=2)
    ap.add_argument("--thinking-level", default="medium", choices=("low", "medium", "high"))
    ap.add_argument("--max-usd", type=float, default=11.0, help="Hard USD budget cap.")
    ap.add_argument("--resume", type=str, default=None, help="Path to existing ai_loop_*.json to resume missing cells.")
    ap.add_argument("--execute", action="store_true", help="Actually invoke google-genai Interactions API (disabled by default).")
    args = ap.parse_args()

    selected_tasks = [t for t in TASKS if (not args.tasks or t["id"] in args.tasks)]
    est = estimate_cost(args.models, args.langs, selected_tasks, args.reps, args.max_repairs)
    print(json.dumps({"mode": "EXECUTE" if args.execute else "DRY_RUN", "estimate": est, "budget_cap_usd": args.max_usd}, indent=2))

    if not args.execute:
        print("\n[DRY-RUN COMPLETE] No API calls were made. Pass --execute after user budget approval.")
        return 0

    if not os.environ.get("GEMINI_API_KEY"):
        print("ERROR: GEMINI_API_KEY is not set.", file=sys.stderr)
        return 2

    sys.path.insert(0, str(ROOT / "benchmarks"))
    from run_benchmarks import refresh_windows_env
    env = refresh_windows_env()

    from google import genai  # current SDK >= 3.5.0
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import threading

    client = genai.Client()
    lock = threading.Lock()
    spent_usd = [0.0]
    records: list[dict[str, object]] = []
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    completed_keys: set[tuple[str, str, str, int]] = set()
    if args.resume:
        out_file = Path(args.resume)
        if out_file.exists():
            prev = json.loads(out_file.read_text(encoding="utf-8"))
            spent_usd[0] = float(prev.get("spent_usd", 0.0))
            records = list(prev.get("records", []))
            completed_keys = {(str(r["model"]), str(r["lang"]), str(r["task_id"]), int(r["rep"])) for r in records}
            print(f"[RESUME] Loaded {len(records)} existing records (spent=${spent_usd[0]:.4f}) from {out_file}")
    else:
        out_file = RESULTS_DIR / f"ai_loop_{int(time.time())}.json"

    jobs: list[tuple[str, str, dict[str, object], int]] = []
    for model in args.models:
        for lang in args.langs:
            for task in selected_tasks:
                for rep in range(args.reps):
                    if (model, lang, str(task["id"]), rep) not in completed_keys:
                        jobs.append((model, lang, task, rep))
    total_target = len(completed_keys) + len(jobs)

    def run_job(job: tuple[str, str, dict[str, object], int]) -> Optional[dict[str, object]]:
        model, lang, task, rep = job
        in_price, out_price = PRICING_USD_PER_1M[model]
        with lock:
            if spent_usd[0] >= args.max_usd:
                return None

        base_prompt = (
            f"Language: {lang}\nTask ({task['id']}): {task['spec']}\n"
            "Return ONLY one fenced code block containing a complete, standalone runnable program with no extra commentary."
        )
        if lang == "verispec":
            base_prompt = VERISPEC_GRAMMAR_BRIEF + "\n" + base_prompt

        prev_id: Optional[str] = None
        rec: dict[str, object] = {
            "model": model, "lang": lang, "task_id": task["id"], "rep": rep,
            "turns": 0, "compile_at_1": False, "pass_at_1": False,
            "compiled_final": False, "passed_all_final": False,
            "silent_bug_escape": False, "input_tokens": 0, "output_tokens": 0,
        }
        cur_prompt = base_prompt

        for turn in range(args.max_repairs + 1):
            with lock:
                if spent_usd[0] >= args.max_usd:
                    rec["budget_stopped"] = True
                    break
            kwargs: dict[str, object] = {
                "model": model,
                "input": cur_prompt,
                "generation_config": {
                    "thinking_level": args.thinking_level,
                    "max_output_tokens": 32768,
                    "seed": 100 + rep,
                },
            }
            if prev_id:
                kwargs["previous_interaction_id"] = prev_id

            interaction = None
            for attempt in range(4):
                try:
                    interaction = client.interactions.create(**kwargs)  # type: ignore[arg-type]
                    break
                except Exception as exc:
                    if attempt == 3:
                        rec["api_error"] = str(exc)[:300]
                        break
                    time.sleep(2.5 * (attempt + 1))
            if interaction is None:
                break
            prev_id = getattr(interaction, "id", None)
            usage = getattr(interaction, "usage", None)
            in_t = getattr(usage, "total_input_tokens", 0) or 0
            out_t = (getattr(usage, "total_output_tokens", 0) or 0) + (getattr(usage, "total_thought_tokens", 0) or 0)
            turn_cost = (in_t / 1e6) * in_price + (out_t / 1e6) * out_price
            rec["input_tokens"] = int(rec["input_tokens"]) + int(in_t)  # type: ignore[arg-type]
            rec["output_tokens"] = int(rec["output_tokens"]) + int(out_t)  # type: ignore[arg-type]
            with lock:
                spent_usd[0] += turn_cost
                cur_spent = spent_usd[0]
            rec["turns"] = turn + 1

            code = extract_code_block(interaction.output_text or "")
            ev = compile_and_test(lang, code, task, env)
            if turn == 0:
                rec["compile_at_1"] = bool(ev.get("compiled"))
                rec["pass_at_1"] = bool(ev.get("passed_all"))
            rec["compiled_final"] = bool(ev.get("compiled"))
            rec["passed_all_final"] = bool(ev.get("passed_all"))
            rec["silent_bug_escape"] = bool(ev.get("silent_bug_escape"))
            if not ev.get("compiled"):
                rec["last_err"] = str(ev.get("error", ""))[:240]
            elif not ev.get("passed_all"):
                rec["last_err"] = str(ev.get("smoke_err") or ev.get("hidden_err") or "")[:240]
            else:
                rec["last_err"] = ""

            if ev.get("compiled") and ev.get("smoke_ok"):
                break

            fb = ev.get("error") if not ev.get("compiled") else ev.get("smoke_err")
            cur_prompt = (
                f"Your previous {lang} solution failed verification:\n{fb}\n\n"
                "Fix the error and return ONLY the complete corrected program inside one fenced code block."
            )

        with lock:
            records.append(rec)
            out_file.write_text(json.dumps({"spent_usd": round(spent_usd[0], 4), "records": records}, indent=2), encoding="utf-8")
            print(
                f"[{len(records):3d}/{total_target} | {model} | {lang:8s} | {task['id']} | r={rep}] "
                f"c@1={rec['compile_at_1']} p@1={rec['pass_at_1']} final={rec['passed_all_final']} "
                f"escape={rec['silent_bug_escape']} turns={rec['turns']} spent=${spent_usd[0]:.3f}",
                flush=True,
            )
        return rec

    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(run_job, j) for j in jobs]
        for f in as_completed(futs):
            f.result()

    out_file.write_text(json.dumps({"spent_usd": round(spent_usd[0], 4), "records": records}, indent=2), encoding="utf-8")
    print(f"\nSaved Interactions API results to {out_file} (total spent=${spent_usd[0]:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
