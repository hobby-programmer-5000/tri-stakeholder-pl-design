import sys
import time

def run_once(path: str) -> tuple[int, int, int, int, int]:
    bal = [1_000_000] * 1000
    daily = [0] * 1000
    settled = 0
    rejected = 0
    settled_cents = 0
    fee_cents = 0

    with open(path, "r", encoding="utf-8", buffering=65536) as f:
        for line in f:
            parts = line.rstrip("\r\n").split("|")
            if len(parts) < 6:
                continue
            acct = int(parts[1])
            tier = int(parts[2])
            amt = int(parts[3])
            bps = int(parts[4])
            act = int(parts[5])
            if amt <= 0 or bps < 0 or bps > 1000 or acct < 0 or acct >= 1000:
                rejected += 1
                continue
            fee = (amt * bps + 5000) // 10000
            if act == 0:
                bal[acct] += amt - fee
                settled += 1
                settled_cents += amt
                fee_cents += fee
            else:
                limit = 500_000 if tier == 1 else 150_000
                if daily[acct] + amt > limit or amt + fee > bal[acct]:
                    rejected += 1
                    continue
                bal[acct] -= amt + fee
                daily[acct] += amt
                settled += 1
                settled_cents += amt
                fee_cents += fee
    return settled, rejected, settled_cents, fee_cents, sum(bal)

def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(1)
    path = sys.argv[1]
    reps = max(1, int(sys.argv[2])) if len(sys.argv) > 2 else 1
    r = (0, 0, 0, 0, 0)
    if reps > 1:
        r = run_once(path)
    t0 = time.perf_counter_ns()
    for _ in range(reps):
        r = run_once(path)
    t1 = time.perf_counter_ns()
    ms = (t1 - t0) / 1e6 / reps
    print(f"RESULT={r[0]}:{r[1]}:{r[2]}:{r[3]}:{r[4]} WARM_MS={ms:.4f}")

if __name__ == "__main__":
    main()
