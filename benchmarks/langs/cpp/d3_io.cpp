#include <iostream>
#include <fstream>
#include <string>
#include <string_view>
#include <unordered_map>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>

static int64_t parse_i64(std::string_view sv) {
    int64_t v = 0;
    for (char c : sv) if (c >= '0' && c <= '9') v = v * 10 + (c - '0');
    return v;
}

struct Res { int64_t valid = 0, errs = 0, bytes = 0, sum_max = 0, groups = 0; };

static Res run_once(const char* path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) { std::cerr << "Cannot open " << path << "\n"; std::exit(1); }
    std::string line;
    line.reserve(256);
    std::unordered_map<std::string, int64_t> max_lat;
    max_lat.reserve(64);
    Res r;
    std::string key;
    key.reserve(32);

    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::string_view sv(line);
        std::string_view f[6];
        int fc = 0; size_t st = 0;
        for (size_t i = 0; i <= sv.size() && fc < 6; ++i) {
            if (i == sv.size() || sv[i] == '|') { f[fc++] = sv.substr(st, i - st); st = i + 1; }
        }
        if (fc < 6) continue;
        int64_t status = parse_i64(f[3]);
        if (status < 200 || status >= 600) continue;
        int64_t lat = parse_i64(f[4]);
        int64_t bsz = parse_i64(f[5]);
        r.valid++;
        if (status >= 500) r.errs++;
        r.bytes += bsz;

        key.clear();
        key.append(f[1]); key.push_back('|'); key.append(f[2]);
        auto it = max_lat.find(key);
        if (it == max_lat.end()) max_lat.emplace(key, lat);
        else if (lat > it->second) it->second = lat;
    }
    r.groups = static_cast<int64_t>(max_lat.size());
    for (const auto& kv : max_lat) r.sum_max += kv.second;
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
    std::cout << "RESULT=" << r.valid << ":" << r.errs << ":" << r.bytes << ":" << r.sum_max << ":" << r.groups
              << " WARM_MS=" << std::fixed << std::setprecision(4) << ms << "\n";
    return 0;
}
