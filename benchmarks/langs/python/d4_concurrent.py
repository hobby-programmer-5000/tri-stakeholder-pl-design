from concurrent.futures import ThreadPoolExecutor
import sys
import time

PARTS = 6
ITEMS = 2_000_000
MOD_PM = 2_147_483_647

def worker(tid: int) -> int:
    acc = 0
    base = (tid + 1) * 1_000_003 + 1
    mod_pm = MOD_PM
    for i in range(ITEMS):
        x = (base + i * 7) % mod_pm
        if x == 0:
            x = 1
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        x = (x * 48271) % mod_pm
        acc += x % 1009
    return acc

def run_once() -> int:
    with ThreadPoolExecutor(max_workers=PARTS) as ex:
        return sum(ex.map(worker, range(PARTS)))

def main() -> None:
    reps = max(1, int(sys.argv[1])) if len(sys.argv) > 1 else 1
    res = 0
    if reps > 1:
        res = run_once()
    t0 = time.perf_counter_ns()
    for _ in range(reps):
        res = run_once()
    t1 = time.perf_counter_ns()
    ms = (t1 - t0) / 1e6 / reps
    print(f"RESULT={res} WARM_MS={ms:.4f}")

if __name__ == "__main__":
    main()
