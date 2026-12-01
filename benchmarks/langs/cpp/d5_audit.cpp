#include <iostream>
#include <fstream>
#include <string>
#include <string_view>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>

static int64_t parse_i64(std::string_view sv) {
    size_t i = 0; bool neg = false;
    if (i < sv.size() && sv[i] == '-') { neg = true; ++i; }
    int64_t v = 0;
    for (; i < sv.size(); ++i) { char c = sv[i]; if (c >= '0' && c <= '9') v = v * 10 + (c - '0'); }
    return neg ? -v : v;
}

struct Res { int64_t settled = 0, rejected = 0, settled_cents = 0, fee_cents = 0, bal_sum = 0; };

static Res run_once(const char* path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) { std::cerr << "Cannot open " << path << "\n"; std::exit(1); }
    std::array<int64_t, 1000> bal, daily;
    bal.fill(1000000LL); daily.fill(0);
    Res r;
    std::string line; line.reserve(128);
    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::string_view sv(line);
        std::string_view f[6]; int fc = 0; size_t st = 0;
        for (size_t i = 0; i <= sv.size() && fc < 6; ++i)
            if (i == sv.size() || sv[i] == '|') { f[fc++] = sv.substr(st, i - st); st = i + 1; }
        if (fc < 6) continue;
        int64_t acct = parse_i64(f[1]), tier = parse_i64(f[2]), amt = parse_i64(f[3]), bps = parse_i64(f[4]), act = parse_i64(f[5]);
        if (amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000) { r.rejected++; continue; }
        int64_t fee = static_cast<int64_t>((static_cast<__int128>(amt) * static_cast<__int128>(bps) + 5000) / 10000);
        if (act == 0) {
            bal[acct] += (amt - fee);
            r.settled++; r.settled_cents += amt; r.fee_cents += fee;
        } else {
            int64_t limit = (tier == 1) ? 500000LL : 150000LL;
            if (daily[acct] + amt > limit || amt + fee > bal[acct]) { r.rejected++; continue; }
            bal[acct] -= (amt + fee);
            daily[acct] += amt;
            r.settled++; r.settled_cents += amt; r.fee_cents += fee;
        }
    }
    for (int64_t b : bal) r.bal_sum += b;
    return r;
}

int main(int argc, char** argv) {
    if (argc < 2) return 1;
    const char* path = argv[1];
    int reps = (argc > 2) ? std::max(1, std::atoi(argv[2])) : 1;
    Res r;
    if (reps > 1) r = run_once(path);
    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < reps; ++i) r = run_once(path);
    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count() / reps;
    std::cout << "RESULT=" << r.settled << ":" << r.rejected << ":" << r.settled_cents << ":" << r.fee_cents << ":" << r.bal_sum
              << " WARM_MS=" << std::fixed << std::setprecision(4) << ms << "\n";
    return 0;
}
