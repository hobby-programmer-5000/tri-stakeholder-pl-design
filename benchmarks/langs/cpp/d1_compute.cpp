#include <iostream>
#include <vector>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <utility>

static int64_t run_once() {
    constexpr int N = 256;
    constexpr int STEPS = 300;
    std::vector<double> u(N * N, 0.0), v(N * N, 0.0);
    for (int c = 0; c < N; ++c) {
        double val = static_cast<double>((c * 7) % 100) * 0.5;
        u[c] = val; v[c] = val;
    }
    for (int r : {127, 128})
        for (int c : {127, 128})
            u[r * N + c] = v[r * N + c] = 1000.0;

    for (int s = 0; s < STEPS; ++s) {
        for (int r = 1; r < N - 1; ++r) {
            int row = r * N;
            for (int c = 1; c < N - 1; ++c) {
                int idx = row + c;
                double center = u[idx];
                v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
            }
        }
        std::swap(u, v);
    }
    double sum = 0.0;
    for (double x : u) sum += x;
    return static_cast<int64_t>(sum * 100.0 + 0.5);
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
