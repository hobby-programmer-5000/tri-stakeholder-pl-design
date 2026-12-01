#include <iostream>
#include <vector>
#include <queue>
#include <unordered_map>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>

static inline int64_t lcg_next(int64_t& s) {
    s = (s * 1103515245LL + 12345LL) & 0x7fffffffLL;
    return s;
}

static int64_t run_once() {
    constexpr int64_t V = 15000, E = 90000, INF = 1000000000000LL;
    std::vector<int64_t> head(V, -1), to(E), wt(E), nxt(E);
    int64_t s = 42;
    for (int64_t i = 0; i < E; ++i) {
        int64_t u = lcg_next(s) % V;
        int64_t v = lcg_next(s) % V;
        int64_t w = (lcg_next(s) % 1000) + 1;
        to[i] = v; wt[i] = w; nxt[i] = head[u]; head[u] = i;
    }

    std::unordered_map<uint64_t, int64_t> mp;
    mp.reserve(32768);
    for (int64_t i = 0; i < 100000; ++i) {
        uint64_t k = static_cast<uint64_t>(lcg_next(s) % 25000);
        int64_t inc = lcg_next(s) % 100;
        mp[k] += inc;
    }
    int64_t map_sum = 0;
    for (uint64_t k = 0; k < 25000; ++k) {
        auto it = mp.find(k);
        if (it != mp.end()) map_sum += it->second;
    }

    using P = std::pair<int64_t, int64_t>;
    std::vector<int64_t> dist(V);
    int64_t total_dist = 0;
    for (int si = 0; si < 6; ++si) {
        std::fill(dist.begin(), dist.end(), INF);
        int64_t src = si * 2500;
        dist[src] = 0;
        std::priority_queue<P, std::vector<P>, std::greater<P>> pq;
        pq.emplace(0, src);
        while (!pq.empty()) {
            auto [d, u] = pq.top(); pq.pop();
            if (d > dist[u]) continue;
            for (int64_t e = head[u]; e != -1; e = nxt[e]) {
                int64_t v = to[e], nd = d + wt[e];
                if (nd < dist[v]) { dist[v] = nd; pq.emplace(nd, v); }
            }
        }
        for (int64_t d : dist) if (d < INF) total_dist += d;
    }
    return (total_dist + map_sum) % 1000000007LL;
}

int main(int argc, char** argv) {
    int reps = (argc > 1) ? std::max(1, std::atoi(argv[1])) : 1;
    int64_t res = 0;
    if (reps > 1) res = run_once();
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < reps; ++i) res = run_once();
    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count() / reps;
    std::cout << "RESULT=" << res << " WARM_MS=" << std::fixed << std::setprecision(4) << ms << "\n";
    return 0;
}
