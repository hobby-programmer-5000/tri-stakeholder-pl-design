"""Generate deterministic shared datasets for D3_io and D5_audit benchmarks."""

from __future__ import annotations

from pathlib import Path


def lcg_next(state: int) -> int:
    return (state * 1103515245 + 12345) & 0x7FFFFFFF


def generate_logs(out_path: Path, n_lines: int = 300_000) -> None:
    regions = ["us-east", "us-west", "eu-central", "ap-northeast"]
    services = ["auth", "billing", "catalog", "checkout", "search", "telemetry"]
    statuses = [200, 200, 200, 200, 201, 204, 400, 404, 500, 503]

    s = 1234567
    buf: list[str] = []
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for i in range(n_lines):
            s = lcg_next(s); reg = regions[(s >> 10) % len(regions)]
            s = lcg_next(s); svc = services[(s >> 10) % len(services)]
            s = lcg_next(s); st = statuses[(s >> 10) % len(statuses)]
            if i % 997 == 0:
                st = 199  # intentionally filtered out (<200)
            s = lcg_next(s); lat = 50 + ((s >> 4) % 45000)
            s = lcg_next(s); bsz = 128 + ((s >> 4) % 32768)
            buf.append(f"{1700000000 + i}|{reg}|{svc}|{st}|{lat}|{bsz}\n")
            if len(buf) >= 20000:
                f.write("".join(buf))
                buf.clear()
        if buf:
            f.write("".join(buf))


def generate_ledger(out_path: Path, n_lines: int = 150_000) -> None:
    s = 7654321
    buf: list[str] = []
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for i in range(n_lines):
            s = lcg_next(s); acct = s % 1000
            s = lcg_next(s); tier = 1 if (s % 4 == 0) else 0
            s = lcg_next(s); action = s % 3  # 0=deposit, 1=withdraw, 2=transfer
            s = lcg_next(s); amt = 100 + (s % 40000)
            s = lcg_next(s); fee_bps = (s % 350)  # 0.00% .. 3.49%
            # Inject deterministic invalid / boundary transactions for policy enforcement
            if i % 50 == 0:
                amt = -amt  # invalid negative amount
            elif i % 73 == 0:
                fee_bps = 1500  # invalid fee > 10%
            elif i % 41 == 0 and action != 0:
                amt = 250000  # triggers daily limit on tier 0
            buf.append(f"{i + 1}|{acct}|{tier}|{amt}|{fee_bps}|{action}\n")
            if len(buf) >= 20000:
                f.write("".join(buf))
                buf.clear()
        if buf:
            f.write("".join(buf))


if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    log_path = data_dir / "bench_logs.txt"
    ledger_path = data_dir / "bench_ledger.txt"
    generate_logs(log_path)
    generate_ledger(ledger_path)
    print(f"Generated {log_path} ({log_path.stat().st_size:,} bytes)")
    print(f"Generated {ledger_path} ({ledger_path.stat().st_size:,} bytes)")
