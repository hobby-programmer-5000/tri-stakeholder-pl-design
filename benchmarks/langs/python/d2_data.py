import heapq
import sys
import time

def run_once() -> int:
    V = 15000
    E = 90000
    INF = 10**12
    head = [-1] * V
    to = [0] * E
    wt = [0] * E
    nxt = [-1] * E

    s = 42
    for i in range(E):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; u = s % V
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; v = s % V
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; w = (s % 1000) + 1
        to[i] = v; wt[i] = w; nxt[i] = head[u]; head[u] = i

    mp: dict[int, int] = {}
    for _ in range(100000):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; k = s % 25000
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF; inc = s % 100
        mp[k] = mp.get(k, 0) + inc
    map_sum = sum(mp.get(k, 0) for k in range(25000))

    total_dist = 0
    heappush = heapq.heappush
    heappop = heapq.heappop
    for si in range(6):
        dist = [INF] * V
        src = si * 2500
        dist[src] = 0
        pq = [(0, src)]
        while pq:
            d, u = heappop(pq)
            if d > dist[u]:
                continue
            e = head[u]
            while e != -1:
                v = to[e]
                nd = d + wt[e]
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(pq, (nd, v))
                e = nxt[e]
        total_dist += sum(d for d in dist if d < INF)

    return (total_dist + map_sum) % 1000000007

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
