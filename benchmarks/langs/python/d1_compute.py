import sys
import time

def run_once() -> int:
    N = 256
    STEPS = 300
    u = [0.0] * (N * N)
    v = [0.0] * (N * N)
    for c in range(N):
        val = ((c * 7) % 100) * 0.5
        u[c] = val
        v[c] = val
    for r in (127, 128):
        for c in (127, 128):
            u[r * N + c] = 1000.0
            v[r * N + c] = 1000.0

    for _ in range(STEPS):
        for r in range(1, N - 1):
            row = r * N
            row_up = row - N
            row_dn = row + N
            for c in range(1, N - 1):
                idx = row + c
                center = u[idx]
                v[idx] = center + 0.2 * (u[row_up + c] + u[row_dn + c] + u[idx - 1] + u[idx + 1] - 4.0 * center)
        u, v = v, u

    return int(sum(u) * 100.0 + 0.5)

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
