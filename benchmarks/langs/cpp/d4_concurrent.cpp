#include <iostream>
#include <vector>
#include <thread>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>

static int64_t run_once() {
    constexpr int PARTS = 6;
    constexpr int64_t ITEMS = 2000000LL;
    std::vector<int64_t> out(PARTS, 0);
    std::vector<std::thread> threads;
    threads.reserve(PARTS);
    for (int tid = 0; tid < PARTS; ++tid) {
        threads.emplace_back([tid, &out]() {
            int64_t acc = 0;
            for (int64_t i = 0; i < ITEMS; ++i) {
                int64_t x = ((tid + 1) * 1000003LL + i * 7LL + 1LL) % 2147483647LL;
                if (x == 0) x = 1;
                for (int r = 0; r < 10; ++r) x = (x * 48271LL) % 2147483647LL;
                acc += (x % 1009LL);
            }
            out[tid] = acc;
        });
    }
    for (auto& t : threads) t.join();
    int64_t total = 0;
    for (int64_t v : out) total += v;
    return total;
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
