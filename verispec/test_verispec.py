"""Self-test suite verifying VeriSpec static checks, negative traps, contracts, parallelism, and native codegen."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from verispec.cli import compile_source


def _check_fails_with(code_text: str, expected_err_code: str) -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "neg.vs"
        p.write_text(code_text, encoding="utf-8")
        res = compile_source(p, check_only=True)
        assert not res["ok"], f"Expected failure {expected_err_code}, but succeeded!"
        codes = [d["code"] for d in res["diagnostics"]]  # type: ignore[index]
        assert expected_err_code in codes, f"Expected {expected_err_code}, got {codes}: {res['diagnostics']}"


def test_negative_static_checks() -> None:
    # 1. Effect violation: pure calling io
    _check_fails_with("""
module t1
@domain(compute)
fn bad() -> i64
effects [pure]
{
    print_i64(42);
    return 0;
}
""", "E_EFFECT_VIOLATION")

    # 2. Implicit numeric coercion forbidden (f64 + i64)
    _check_fails_with("""
module t2
@domain(compute)
fn bad(x: f64, y: i64) -> f64
effects [pure]
{
    return x + y;
}
""", "E_TYPE_MISMATCH")

    # 3. Fixed64 constructed from f64 forbidden
    _check_fails_with("""
module t3
@domain(audit)
fn bad(x: f64) -> fixed64
effects [pure]
{
    return fixed64(x);
}
""", "E_FIXED64_FLOAT_CAST")

    # 4. Immutable variable assignment forbidden
    _check_fails_with("""
module t4
@domain(compute)
fn bad() -> i64
effects [pure]
{
    let x: i64 = 10;
    x = 20;
    return x;
}
""", "E_IMMUTABLE_ASSIGN")

    # 5. Ignored Result forbidden
    _check_fails_with("""
module t5
@domain(audit)
fn helper(x: i64) -> Result<i64, i32>
effects [pure]
{
    return ok(x);
}
@domain(audit)
fn bad() -> i64
effects [pure]
{
    helper(5);
    return 0;
}
""", "E_UNUSED_RESULT")

    # 6. Parallel data race statically blocked
    _check_fails_with("""
module t6
@domain(concurrent)
fn bad() -> i64
effects [alloc, parallel]
{
    var shared: i64 = 0;
    let out: Array<i64> = array_new<i64>(4);
    parallel_for tid in 0..4 into out {
        shared = shared + 1;
        out[tid] = tid;
    }
    return shared;
}
""", "E_PARALLEL_RACE")

    # 7. Unchecked block without unchecked effect forbidden
    _check_fails_with("""
module t7
@domain(compute)
fn bad(a: Array<i64>) -> i64
effects [pure]
{
    unchecked {
        return a[0];
    }
}
""", "E_EFFECT_VIOLATION")


def test_positive_end_to_end_native() -> None:
    src = """
module demo_e2e

@domain(audit)
fn settle(bal: fixed64, amt: fixed64, fee_bps: i64) -> Result<fixed64, i32>
effects [pure]
requires fixed64_raw(bal) >= 0
requires fixed64_raw(amt) > 0
ensures !is_ok(result) || fixed64_raw(unwrap(result)) >= 0
{
    let fee: fixed64 = fixed64_mul_bps(amt, fee_bps);
    let total: fixed64 = amt + fee;
    if total > bal {
        return err<fixed64>(1);
    }
    return ok(bal - total);
}

@domain(concurrent)
fn main() -> i32
effects [alloc, parallel, io]
{
    let r1: Result<fixed64, i32> = settle(fixed64(10000), fixed64(1000), 250);
    let out: Array<u64> = array_new<u64>(4);
    parallel_for tid in 0..4 into out {
        var acc: u64 = u64(tid + 1);
        for i in 0..1000 {
            acc = acc + u64(i);
        }
        out[tid] = acc;
    }
    var sum: u64 = 0;
    for t in 0..4 {
        sum = sum + out[t];
    }
    print_i64(fixed64_raw(unwrap(r1)));
    print_str("|");
    print_u64(sum);
    print_nl();
    array_free(out);
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "demo.vs"
        exe = Path(td) / "demo.exe"
        audit = Path(td) / "demo.audit.md"
        p.write_text(src, encoding="utf-8")
        res = compile_source(p, out_exe=exe, audit_out=audit)
        assert res["ok"], f"Compile failed: {res}"
        run = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
        # 10000 - (1000 + 25) = 8975
        # sum_{t=0..3} ((t+1) + sum_{i=0..999} i) = (1+2+3+4) + 4*(999*1000/2) = 10 + 1998000 = 1998010
        assert run.stdout.strip() == "8975|1998010", f"Unexpected stdout: {run.stdout!r}"
        assert audit.exists(), "Audit card not generated"
        print("E2E Native Output:", run.stdout.strip(), "| Build:", res["total_build_ms"], "ms | Bin:", res["binary_bytes"], "bytes")


def test_runtime_contract_trap() -> None:
    src = """
module trap_test

@domain(audit)
fn positive_only(x: i64) -> i64
effects [pure]
requires x > 0
{
    return x * 2;
}

@domain(audit)
fn main() -> i32
effects [pure]
{
    let y: i64 = positive_only(-5);
    return i32(y);
}
"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "trap.vs"
        exe = Path(td) / "trap.exe"
        p.write_text(src, encoding="utf-8")
        res = compile_source(p, out_exe=exe)
        assert res["ok"], f"Compile failed: {res}"
        run = subprocess.run([str(exe)], capture_output=True, text=True)
        assert run.returncode == 99 and "CONTRACT_REQUIRES" in run.stderr, f"Expected contract trap, got rc={run.returncode}, stderr={run.stderr!r}"


if __name__ == "__main__":
    test_negative_static_checks()
    test_positive_end_to_end_native()
    test_runtime_contract_trap()
    print("ALL VERISPEC SELF-TESTS PASSED!")
