#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <inttypes.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
static int64_t now_ns(void) {
    static LARGE_INTEGER f = {0};
    if (!f.QuadPart) QueryPerformanceFrequency(&f);
    LARGE_INTEGER c; QueryPerformanceCounter(&c);
    return (int64_t)(((__int128)c.QuadPart * 1000000000LL) / f.QuadPart);
}
#else
#include <time.h>
static int64_t now_ns(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000000LL + ts.tv_nsec;
}
#endif

static uint64_t fnv1a(const char *p, size_t n) {
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < n; i++) { h ^= (uint64_t)(unsigned char)p[i]; h *= 1099511628211ULL; }
    return h;
}

static int64_t parse_i64(const char *p, size_t n) {
    int64_t v = 0;
    for (size_t i = 0; i < n; i++) { char c = p[i]; if (c >= '0' && c <= '9') v = v * 10 + (c - '0'); }
    return v;
}

typedef struct { int64_t valid, errs, bytes, sum_max, groups; } Res;

static Res run_once(const char *path) {
    FILE *fp = fopen(path, "rb");
    if (!fp) { fprintf(stderr, "Cannot open %s\n", path); exit(1); }
    char *iobuf = malloc(65536);
    setvbuf(fp, iobuf, _IOFBF, 65536);
    char line[4096];

    uint64_t keys[128] = {0};
    int64_t max_lat[128] = {0};
    uint8_t used[128] = {0};
    int64_t groups = 0, valid = 0, errs = 0, total_bytes = 0;

    while (fgets(line, sizeof(line), fp)) {
        size_t len = strlen(line);
        while (len > 0 && (line[len-1] == '\n' || line[len-1] == '\r')) len--;
        const char *f[6]; size_t fl[6]; int fc = 0; size_t st = 0;
        for (size_t i = 0; i <= len && fc < 6; i++) {
            if (i == len || line[i] == '|') { f[fc] = line + st; fl[fc] = i - st; fc++; st = i + 1; }
        }
        if (fc < 6) continue;
        int64_t status = parse_i64(f[3], fl[3]);
        if (status < 200 || status >= 600) continue;
        int64_t lat = parse_i64(f[4], fl[4]);
        int64_t bsz = parse_i64(f[5], fl[5]);
        valid++;
        if (status >= 500) errs++;
        total_bytes += bsz;

        uint64_t kh = (fnv1a(f[1], fl[1]) * 1099511628211ULL) ^ fnv1a(f[2], fl[2]);
        uint64_t idx = kh & 127ULL;
        while (used[idx] && keys[idx] != kh) idx = (idx + 1) & 127ULL;
        if (!used[idx]) { used[idx] = 1; keys[idx] = kh; max_lat[idx] = lat; groups++; }
        else if (lat > max_lat[idx]) max_lat[idx] = lat;
    }
    fclose(fp); free(iobuf);
    int64_t sum_max = 0;
    for (int i = 0; i < 128; i++) if (used[i]) sum_max += max_lat[i];
    Res r = { valid, errs, total_bytes, sum_max, groups };
    return r;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "Usage: d3_io <file> [reps]\n"); return 1; }
    const char *path = argv[1];
    int reps = (argc > 2) ? atoi(argv[2]) : 1;
    if (reps < 1) reps = 1;
    Res r = {0};
    if (reps > 1) r = run_once(path);
    int64_t t0 = now_ns();
    for (int i = 0; i < reps; i++) r = run_once(path);
    int64_t t1 = now_ns();
    double ms = (double)(t1 - t0) / 1e6 / (double)reps;
    printf("RESULT=%" PRId64 ":%" PRId64 ":%" PRId64 ":%" PRId64 ":%" PRId64 " WARM_MS=%.4f\n",
           r.valid, r.errs, r.bytes, r.sum_max, r.groups, ms);
    return 0;
}
