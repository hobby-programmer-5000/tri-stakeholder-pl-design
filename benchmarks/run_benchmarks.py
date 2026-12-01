"""Controlled 12-Language x 5-Domain Benchmark Harness (Build, Cold/Warm Time, Peak RSS, Size, Checksum)."""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
LANGS_DIR = ROOT / "langs"
BUILD_DIR = ROOT / "build"
DATA_DIR = ROOT / "data"
AUDIT_DIR = ROOT / "audits"
RESULTS_DIR = ROOT / "results"

DOMAINS = ["d1_compute", "d2_data", "d3_io", "d4_concurrent", "d5_audit"]
JAVA_CLASS = {
    "d1_compute": "D1Compute",
    "d2_data": "D2Data",
    "d3_io": "D3Io",
    "d4_concurrent": "D4Concurrent",
    "d5_audit": "D5Audit",
}
LANGUAGES = [
    "c", "cpp", "rust", "zig", "verispec", "csharp", "go", "swift", "java", "node", "bun", "python"
]
LANG_DISPLAY = {
    "c": "C (GCC 16)",
    "cpp": "C++ (G++ 16)",
    "rust": "Rust 1.100",
    "zig": "Zig 0.17",
    "verispec": "VeriSpec (Ours)",
    "csharp": "C# (.NET 9)",
    "go": "Go 1.27",
    "swift": "Swift 6.4",
    "java": "Java 25 LTS",
    "node": "Node.js 24",
    "bun": "Bun 1.4",
    "python": "Python 3.15",
}


# ---- Exact Win32 Kernel Peak Working Set Measurement ----

class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_uint32),
        ("PageFaultCount", ctypes.c_uint32),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def _get_peak_rss_bytes_win32(handle: int) -> int:
    pmc = PROCESS_MEMORY_COUNTERS()
    pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
    psapi = ctypes.WinDLL("psapi.dll")
    ok = psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle), ctypes.byref(pmc), pmc.cb)
    return int(pmc.PeakWorkingSetSize) if ok else 0


def run_measured(cmd: list[str], env: dict[str, str], cwd: Optional[Path] = None) -> tuple[int, str, str, float, float]:
    """Run subprocess and return (rc, stdout, stderr, wall_ms, peak_rss_mb)."""
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        cwd=str(cwd) if cwd else None,
    )
    stdout, stderr = proc.communicate()
    wall_ms = (time.perf_counter() - t0) * 1000.0
    peak_mb = 0.0
    if os.name == "nt" and hasattr(proc, "_handle") and proc._handle:
        try:
            peak_mb = _get_peak_rss_bytes_win32(int(proc._handle)) / (1024.0 * 1024.0)
        except Exception:
            peak_mb = 0.0
    return proc.returncode, stdout, stderr, wall_ms, peak_mb


def refresh_windows_env() -> dict[str, str]:
    env = dict(os.environ)
    if os.name == "nt":
        import winreg
        parts: list[str] = []
        for root_key, subkey in [
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
            (winreg.HKEY_CURRENT_USER, r"Environment"),
        ]:
            try:
                with winreg.OpenKey(root_key, subkey) as k:
                    p, _ = winreg.QueryValueEx(k, "Path")
                    if p:
                        parts.append(os.path.expandvars(p))
            except OSError:
                pass
            try:
                with winreg.OpenKey(root_key, subkey) as k:
                    sdk, _ = winreg.QueryValueEx(k, "SDKROOT")
                    if sdk:
                        env["SDKROOT"] = os.path.expandvars(sdk)
            except OSError:
                pass
        if parts:
            env["PATH"] = ";".join(parts)
        if not env.get("SDKROOT"):
            cand = Path(env.get("LOCALAPPDATA", "")) / "Programs" / "Swift" / "Platforms"
            if cand.exists():
                for sd in cand.rglob("Windows.sdk"):
                    if sd.is_dir():
                        env["SDKROOT"] = str(sd)
                        break
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    os.environ["PATH"] = env.get("PATH", os.environ.get("PATH", ""))
    if "SDKROOT" in env:
        os.environ["SDKROOT"] = env["SDKROOT"]
    os.environ["PYTHONPATH"] = env["PYTHONPATH"]
    return env


def source_file_for(lang: str, domain: str) -> Path:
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


def build_once(lang: str, domain: str, env: dict[str, str]) -> tuple[bool, float, int, str]:
    """Compile (if compiled) and return (ok, build_ms, artifact_bytes, error_msg)."""
    out_dir = BUILD_DIR / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    src = source_file_for(lang, domain)

    if lang in ("node", "bun", "python"):
        return True, 0.0, src.stat().st_size, ""

    exe = out_dir / f"{domain}.exe"
    if exe.exists():
        exe.unlink()

    t0 = time.perf_counter()
    if lang == "c":
        cmd = ["gcc", "-O3", "-std=c11", str(src), "-o", str(exe), "-lm"]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr

    if lang == "cpp":
        cmd = ["g++", "-O3", "-std=c++20", str(src), "-o", str(exe)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr

    if lang == "rust":
        cmd = ["rustc", "-O", str(src), "-o", str(exe)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr

    if lang == "zig":
        cmd = ["zig", "build-exe", "-OReleaseFast", f"-femit-bin={exe}", str(src)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=str(out_dir))
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr

    if lang == "verispec":
        audit_md = AUDIT_DIR / f"{domain}.audit.md"
        cmd = [sys.executable, "-m", "verispec.cli", str(src), "-o", str(exe), "--audit-out", str(audit_md), "--backend", "gcc"]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr + p.stdout

    if lang == "go":
        cmd = ["go", "build", "-o", str(exe), str(src)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr

    if lang == "swift":
        sdk = env.get("SDKROOT", "")
        cmd = ["swiftc", "-O", "-sdk", sdk, str(src), "-o", str(exe)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        return p.returncode == 0, ms, exe.stat().st_size if exe.exists() else 0, p.stderr

    if lang == "java":
        cls = out_dir / f"{JAVA_CLASS[domain]}.class"
        if cls.exists():
            cls.unlink()
        cmd = ["javac", "-d", str(out_dir), str(src)]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        size = sum(f.stat().st_size for f in out_dir.glob(f"{JAVA_CLASS[domain]}*.class"))
        return p.returncode == 0, ms, size, p.stderr

    if lang == "csharp":
        proj_dir = LANGS_DIR / "csharp" / domain
        for sub in ("bin", "obj"):
            sp = proj_dir / sub
            if sp.exists():
                shutil.rmtree(sp, ignore_errors=True)
        cs_out = out_dir / domain
        if cs_out.exists():
            shutil.rmtree(cs_out, ignore_errors=True)
        cmd = ["dotnet", "build", str(proj_dir), "-c", "Release", "-o", str(cs_out), "--nologo", "-v", "q"]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ms = (time.perf_counter() - t0) * 1000.0
        dll = cs_out / f"{domain}.dll"
        cs_exe = cs_out / f"{domain}.exe"
        size = (dll.stat().st_size if dll.exists() else 0) + (cs_exe.stat().st_size if cs_exe.exists() else 0)
        return p.returncode == 0, ms, size, p.stderr + p.stdout

    raise ValueError(lang)


def run_cmd_for(lang: str, domain: str, reps: int) -> list[str]:
    out_dir = BUILD_DIR / lang
    extra: list[str] = []
    if domain == "d3_io":
        extra.append(str(DATA_DIR / "bench_logs.txt"))
    elif domain == "d5_audit":
        extra.append(str(DATA_DIR / "bench_ledger.txt"))
    extra.append(str(reps))

    if lang in ("c", "cpp", "rust", "zig", "verispec", "go", "swift"):
        return [str(out_dir / f"{domain}.exe"), *extra]
    if lang == "csharp":
        return [str(out_dir / domain / f"{domain}.exe"), *extra]
    if lang == "java":
        return ["java", "-cp", str(out_dir), JAVA_CLASS[domain], *extra]
    if lang == "node":
        return ["node", str(source_file_for("node", domain)), *extra]
    if lang == "bun":
        return ["bun", str(source_file_for("bun", domain)), *extra]
    if lang == "python":
        py_exe = shutil.which("python") or sys.executable
        return [py_exe, str(source_file_for("python", domain)), *extra]
    raise ValueError(lang)


def parse_output(stdout: str) -> tuple[Optional[str], Optional[float]]:
    m = re.search(r"RESULT=(\S+)\s+WARM_MS=([0-9.]+)", stdout)
    if not m:
        return None, None
    return m.group(1), float(m.group(2))


def source_sloc_and_bytes(path: Path) -> tuple[int, int]:
    text = path.read_text(encoding="utf-8")
    sloc = sum(1 for ln in text.splitlines() if ln.strip() and not ln.strip().startswith(("//", "#", "/*", "*")))
    return sloc, len(text.encode("utf-8"))


def measure_runtime_footprint(env: dict[str, str]) -> dict[str, float]:
    """Approximate standalone runtime binary footprint in MB on this machine for honest deployment comparison."""
    fp: dict[str, float] = {}
    for lang, exe_name in [("node", "node"), ("bun", "bun"), ("python", "python")]:
        w = shutil.which(exe_name, path=env.get("PATH"))
        if w and Path(w).exists():
            fp[lang] = round(Path(w).stat().st_size / (1024.0 * 1024.0), 2)
    return fp


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="Compile all 12x5 and verify exact checksum parity only.")
    ap.add_argument("--cold-runs", type=int, default=5)
    ap.add_argument("--build-runs", type=int, default=3)
    ap.add_argument("--warm-reps", type=int, default=5)
    args = ap.parse_args()

    env = refresh_windows_env()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # First check tool availability
    print("=== Tool Check ===")
    for t in ("gcc", "g++", "rustc", "zig", "dotnet", "go", "swiftc", "javac", "java", "node", "bun", "python"):
        w = shutil.which(t, path=env.get("PATH"))
        print(f"  {t:8s}: {w or 'MISSING'}")
    print(f"  SDKROOT : {env.get('SDKROOT', 'UNSET')}")

    # Step 1: Build & Verify Checksum Parity across all 12 x 5
    gold: dict[str, str] = {}
    results: dict[str, dict[str, dict[str, object]]] = {lang: {} for lang in LANGUAGES}
    failures: list[str] = []

    for domain in DOMAINS:
        print(f"\n================ {domain} ================")
        for lang in LANGUAGES:
            build_times: list[float] = []
            art_bytes = 0
            b_runs = 1 if args.smoke else (1 if lang in ("node", "bun", "python") else args.build_runs)
            ok = False
            err_msg = ""
            for _ in range(b_runs):
                ok, bms, art_bytes, err_msg = build_once(lang, domain, env)
                if not ok:
                    break
                build_times.append(bms)
            if not ok:
                msg = f"BUILD FAIL [{lang}/{domain}]: {err_msg[:300]}"
                print("  " + msg)
                failures.append(msg)
                continue

            # Run 1 smoke check for checksum parity
            cmd_cold = run_cmd_for(lang, domain, 1)
            rc, out, err, wms, peak_mb = run_measured(cmd_cold, env)
            chk, inner_ms = parse_output(out)
            if rc != 0 or chk is None:
                msg = f"RUN FAIL [{lang}/{domain}]: rc={rc} out={out!r} err={err[:250]!r}"
                print("  " + msg)
                failures.append(msg)
                continue

            if domain not in gold:
                gold[domain] = chk
            elif chk != gold[domain]:
                msg = f"CHECKSUM MISMATCH [{lang}/{domain}]: got {chk}, expected {gold[domain]}"
                print("  " + msg)
                failures.append(msg)
                continue

            if args.smoke:
                print(f"  OK {lang:10s} | build={build_times[0]:7.1f}ms | cold={wms:7.1f}ms | inner={inner_ms:7.2f}ms | rss={peak_mb:5.1f}MB | art={art_bytes:8d}B | chk={chk}", flush=True)
                continue

            # Full timed runs: note the parity smoke execution above also primes Windows Defender first-scan on fresh .exe binaries
            # so cold_times measures true fresh process cold startup without AV first-scan jitter.
            cold_times: list[float] = []
            rss_vals: list[float] = [peak_mb]
            n_cold = 2 if (lang == "python" and domain in ("d1_compute", "d4_concurrent")) else args.cold_runs
            for _ in range(n_cold):
                rc2, out2, _, wms2, rss2 = run_measured(cmd_cold, env)
                chk2, inner2 = parse_output(out2)
                assert rc2 == 0 and chk2 == gold[domain]
                cold_times.append(wms2)
                rss_vals.append(rss2)

            # Warm steady-state measurement
            if lang == "python" and domain == "d4_concurrent":
                warm_samples = [inner_ms]  # already single-iter pure inner time (~21s); avoid repeating 10x
            else:
                w_reps = 2 if (lang == "python" and domain == "d1_compute") else args.warm_reps
                cmd_warm = run_cmd_for(lang, domain, w_reps)
                warm_samples = []
                w_trials = 1 if (lang == "python" and domain == "d1_compute") else 3
                for _ in range(w_trials):
                    rcw, outw, _, _, rssw = run_measured(cmd_warm, env)
                    chkw, wm = parse_output(outw)
                    assert rcw == 0 and chkw == gold[domain] and wm is not None
                    warm_samples.append(wm)
                    rss_vals.append(rssw)

            sloc, src_bytes = source_sloc_and_bytes(source_file_for(lang, domain))
            b_med = statistics.median(build_times)
            c_med = statistics.median(cold_times)
            c_iqr = (
                (statistics.quantiles(cold_times, n=4)[2] - statistics.quantiles(cold_times, n=4)[0])
                if len(cold_times) >= 4
                else (max(cold_times) - min(cold_times))
            )
            w_med = statistics.median(warm_samples)
            rss_med = statistics.median(rss_vals)

            results[lang][domain] = {
                "checksum": chk,
                "build_ms_median": round(b_med, 2),
                "build_ms_samples": [round(x, 2) for x in build_times],
                "cold_ms_median": round(c_med, 2),
                "cold_ms_iqr": round(c_iqr, 2),
                "cold_ms_samples": [round(x, 2) for x in cold_times],
                "warm_ms_median": round(w_med, 3),
                "warm_ms_samples": [round(x, 3) for x in warm_samples],
                "peak_rss_mb_median": round(rss_med, 2),
                "artifact_bytes": art_bytes,
                "source_sloc": sloc,
                "source_bytes": src_bytes,
            }
            print(
                f"  OK {lang:10s} | build={b_med:7.1f}ms | cold={c_med:7.1f}ms (IQR {c_iqr:5.1f}) "
                f"| warm={w_med:8.2f}ms | rss={rss_med:5.1f}MB | art={art_bytes:8d}B",
                flush=True,
            )

    if failures:
        print("\n=== FAILURES ===")
        for f in failures:
            print(" -", f)
        return 1

    if args.smoke:
        print("\nALL 12 LANGUAGES x 5 DOMAINS COMPILED AND MATCHED CHECKSUMS 100%!")
        return 0

    # Aggregate Cross-Domain Balance Metrics (Geometric Mean & Max Slowdown)
    best_warm: dict[str, float] = {}
    best_cold: dict[str, float] = {}
    for d in DOMAINS:
        best_warm[d] = min(float(results[l][d]["warm_ms_median"]) for l in LANGUAGES)
        best_cold[d] = min(float(results[l][d]["cold_ms_median"]) for l in LANGUAGES)

    summary: dict[str, dict[str, object]] = {}
    for lang in LANGUAGES:
        warm_ratios = [float(results[lang][d]["warm_ms_median"]) / best_warm[d] for d in DOMAINS]
        cold_ratios = [float(results[lang][d]["cold_ms_median"]) / best_cold[d] for d in DOMAINS]
        gm_warm = math.exp(sum(math.log(r) for r in warm_ratios) / len(warm_ratios))
        gm_cold = math.exp(sum(math.log(r) for r in cold_ratios) / len(cold_ratios))
        total_warm = sum(float(results[lang][d]["warm_ms_median"]) for d in DOMAINS)
        total_cold = sum(float(results[lang][d]["cold_ms_median"]) for d in DOMAINS)
        total_build = sum(float(results[lang][d]["build_ms_median"]) for d in DOMAINS)
        avg_rss = statistics.mean(float(results[lang][d]["peak_rss_mb_median"]) for d in DOMAINS)
        avg_art_kb = statistics.mean(float(results[lang][d]["artifact_bytes"]) for d in DOMAINS) / 1024.0
        total_sloc = sum(int(results[lang][d]["source_sloc"]) for d in DOMAINS)

        summary[lang] = {
            "display": LANG_DISPLAY[lang],
            "total_warm_ms": round(total_warm, 2),
            "total_cold_ms": round(total_cold, 2),
            "total_build_ms": round(total_build, 2),
            "gm_warm_slowdown": round(gm_warm, 3),
            "max_warm_slowdown": round(max(warm_ratios), 3),
            "gm_cold_slowdown": round(gm_cold, 3),
            "max_cold_slowdown": round(max(cold_ratios), 3),
            "avg_peak_rss_mb": round(avg_rss, 2),
            "avg_artifact_kb": round(avg_art_kb, 1),
            "total_sloc": total_sloc,
            "warm_ratios": {d: round(r, 3) for d, r in zip(DOMAINS, warm_ratios)},
        }

    payload = {
        "metadata": {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "domains": DOMAINS,
            "gold_checksums": gold,
            "cold_runs": args.cold_runs,
            "build_runs": args.build_runs,
            "warm_reps": args.warm_reps,
            "runtime_footprint_mb": measure_runtime_footprint(env),
        },
        "per_domain": results,
        "summary": summary,
    }
    out_json = RESULTS_DIR / "benchmark_results.json"
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved full benchmark results to {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
