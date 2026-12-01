"""VeriSpec compiler CLI driver: check, emit Human Audit Card, lower to C11, and compile native binary."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .audit import write_audit_artifacts
from .checker import Checker, Diagnostic
from .codegen_c import CodeGenC
from .lexer import LexError, tokenize
from .parser import ParseError, Parser


def find_c_backend() -> list[str]:
    zig = shutil.which("zig")
    if zig:
        return [zig, "cc"]
    gcc = shutil.which("gcc")
    if gcc:
        return [gcc]
    clang = shutil.which("clang")
    if clang:
        return [clang]
    raise RuntimeError("No native C backend found (expected 'zig', 'gcc', or 'clang' on PATH).")


def compile_source(
    src_path: Path,
    out_exe: Path | None = None,
    audit_out: Path | None = None,
    diagnostics_format: str = "text",
    check_only: bool = False,
    keep_c: bool = False,
    opt_level: str = "-O3",
    backend: str = "auto",
) -> dict[str, object]:
    t0 = time.perf_counter()
    source = src_path.read_text(encoding="utf-8")

    # 1. Lex + Parse
    try:
        tokens = tokenize(source)
        program = Parser(tokens).parse_program()
    except (LexError, ParseError) as exc:
        diag = Diagnostic(
            code=exc.code,
            severity="error",
            line=exc.span.line,
            col=exc.span.col,
            function="<parse>",
            message=exc.message,
            hint=exc.hint,
        )
        return {
            "ok": False,
            "stage": "parse",
            "diagnostics": [diag.to_dict()],
            "frontend_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    # 2. Static type / effect / contract / parallel-safety / WM audit check
    checker = Checker(program)
    diags, metrics = checker.check()
    if checker.has_errors():
        return {
            "ok": False,
            "stage": "check",
            "diagnostics": [d.to_dict() for d in diags],
            "frontend_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    # 3. Emit Human Audit Card
    audit_data: dict[str, object] | None = None
    if audit_out is not None:
        audit_data = write_audit_artifacts(program, str(src_path), metrics, diags, audit_out)

    t_check_done = time.perf_counter()
    if check_only:
        return {
            "ok": True,
            "stage": "check",
            "diagnostics": [d.to_dict() for d in diags],
            "frontend_ms": round((t_check_done - t0) * 1000.0, 3),
            "audit": audit_data,
        }

    # 4. Lower to domain-adaptive C11
    c_code = CodeGenC(program).generate()
    if out_exe is None:
        out_exe = src_path.with_suffix(".exe" if os.name == "nt" else "")
    out_exe.parent.mkdir(parents=True, exist_ok=True)
    c_path = out_exe.with_suffix(".gen.c")
    c_path.write_text(c_code, encoding="utf-8")
    t_lower_done = time.perf_counter()

    # 5. Native compilation via gcc or zig cc
    if backend == "gcc" and shutil.which("gcc"):
        cc_cmd = [shutil.which("gcc")]  # type: ignore[list-item]
    elif backend == "zig" and shutil.which("zig"):
        cc_cmd = [shutil.which("zig"), "cc"]  # type: ignore[list-item]
    else:
        cc_cmd = find_c_backend()

    cmd = [*cc_cmd, opt_level, "-std=c11", str(c_path), "-o", str(out_exe), "-lm"]
    if os.name != "nt":
        cmd.append("-lpthread")

    proc = subprocess.run(cmd, capture_output=True, text=True)
    t_end = time.perf_counter()

    if not keep_c and c_path.exists():
        try:
            c_path.unlink()
        except OSError:
            pass

    if proc.returncode != 0:
        return {
            "ok": False,
            "stage": "backend_cc",
            "cc_cmd": cmd,
            "stderr": proc.stderr,
            "diagnostics": [d.to_dict() for d in diags],
            "frontend_ms": round((t_lower_done - t0) * 1000.0, 3),
            "backend_ms": round((t_end - t_lower_done) * 1000.0, 3),
            "total_build_ms": round((t_end - t0) * 1000.0, 3),
        }

    return {
        "ok": True,
        "stage": "build",
        "output": str(out_exe),
        "binary_bytes": out_exe.stat().st_size,
        "backend": " ".join(cc_cmd),
        "diagnostics": [d.to_dict() for d in diags],
        "frontend_ms": round((t_lower_done - t0) * 1000.0, 3),
        "backend_ms": round((t_end - t_lower_done) * 1000.0, 3),
        "total_build_ms": round((t_end - t0) * 1000.0, 3),
        "audit": audit_data,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="VeriSpec Research Prototype Compiler (v0.1)")
    ap.add_argument("source", type=Path, help="Input .vs source file")
    ap.add_argument("-o", "--output", type=Path, default=None, help="Output executable path")
    ap.add_argument("--audit-out", type=Path, default=None, help="Output Markdown Human Audit Card path")
    ap.add_argument("--diagnostics", choices=("text", "json"), default="text")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--keep-c", action="store_true")
    ap.add_argument("--opt", default="-O3")
    ap.add_argument("--backend", choices=("auto", "zig", "gcc"), default="auto")
    args = ap.parse_args(argv)

    res = compile_source(
        args.source,
        out_exe=args.output,
        audit_out=args.audit_out,
        diagnostics_format=args.diagnostics,
        check_only=args.check_only,
        keep_c=args.keep_c,
        opt_level=args.opt,
        backend=args.backend,
    )

    if args.diagnostics == "json":
        print(json.dumps(res, indent=2))
    else:
        for d in res.get("diagnostics", []):  # type: ignore[attr-defined]
            print(f"[{d['severity'].upper()} {d['code']}] line {d['line']}:{d['col']} ({d['function']}): {d['message']}")
            if d.get("hint"):
                print(f"  hint: {d['hint']}")
        if res.get("ok"):
            if args.check_only:
                print(f"OK (check-only, {res['frontend_ms']} ms)")
            else:
                print(
                    f"BUILT {res['output']} ({res['binary_bytes']} bytes) "
                    f"in {res['total_build_ms']} ms (frontend {res['frontend_ms']} ms + backend {res['backend_ms']} ms)"
                )
        else:
            if res.get("stderr"):
                print(res["stderr"], file=sys.stderr)

    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
