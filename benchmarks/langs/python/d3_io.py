import sys
import time

def run_once(path: str) -> tuple[int, int, int, int, int]:
    max_lat: dict[str, int] = {}
    valid = 0
    errs = 0
    total_bytes = 0
    with open(path, "r", encoding="utf-8", buffering=65536) as f:
        for line in f:
            parts = line.rstrip("\r\n").split("|")
            if len(parts) < 6:
                continue
            status = int(parts[3])
            if status < 200 or status >= 600:
                continue
            lat = int(parts[4])
            bsz = int(parts[5])
            valid += 1
            if status >= 500:
                errs += 1
            total_bytes += bsz
            key = parts[1] + "|" + parts[2]
            prev = max_lat.get(key, -1)
            if lat > prev:
                max_lat[key] = lat
    return valid, errs, total_bytes, sum(max_lat.values()), len(max_lat)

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
