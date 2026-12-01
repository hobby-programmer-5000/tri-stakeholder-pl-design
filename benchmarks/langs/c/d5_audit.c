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

static int64_t parse_i64(const char *p, size_t n) {
    size_t i = 0; int neg = 0;
    if (i < n && p[i] == '-') { neg = 1; i++; }
    int64_t v = 0;
    for (; i < n; i++) { char c = p[i]; if (c >= '0' && c <= '9') v = v * 10 + (c - '0'); }
    return neg ? -v : v;
}

typedef struct { int64_t settled, rejected, settled_cents, fee_cents, bal_sum; } Res;

static Res run_once(const char *path) {
    FILE *fp = fopen(path, "rb");
    if (!fp) { fprintf(stderr, "Cannot open %s\n", path); exit(1); }
    char *iobuf = malloc(65536);
    setvbuf(fp, iobuf, _IOFBF, 65536);
    char line[1024];

    int64_t bal[1000], daily[1000];
    for (int i = 0; i < 1000; i++) { bal[i] = 1000000LL; daily[i] = 0; }
    int64_t settled = 0, rejected = 0, settled_cents = 0, fee_cents = 0;

    while (fgets(line, sizeof(line), fp)) {
        size_t len = strlen(line);
        while (len > 0 && (line[len-1] == '\n' || line[len-1] == '\r')) len--;
        const char *f[6]; size_t fl[6]; int fc = 0; size_t st = 0;
        for (size_t i = 0; i <= len && fc < 6; i++) {
            if (i == len || line[i] == '|') { f[fc] = line + st; fl[fc] = i - st; fc++; st = i + 1; }
        }
        if (fc < 6) continue;
        int64_t acct = parse_i64(f[1], fl[1]);
        int64_t tier = parse_i64(f[2], fl[2]);
        int64_t amt = parse_i64(f[3], fl[3]);
        int64_t bps = parse_i64(f[4], fl[4]);
        int64_t act = parse_i64(f[5], fl[5]);

        if (amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000) { rejected++; continue; }
        int64_t fee = (int64_t)(((__int128)amt * (__int128)bps + 5000) / 10000);
        if (act == 0) {
            bal[acct] += (amt - fee);
            settled++; settled_cents += amt; fee_cents += fee;
        } else {
            int64_t limit = (tier == 1) ? 500000LL : 150000LL;
            if (daily[acct] + amt > limit) { rejected++; continue; }
            if (amt + fee > bal[acct]) { rejected++; continue; }
            bal[acct] -= (amt + fee);
            daily[acct] += amt;
            settled++; settled_cents += amt; fee_cents += fee;
        }
    }
    fclose(fp); free(iobuf);
    int64_t bal_sum = 0;
    for (int i = 0; i < 1000; i++) bal_sum += bal[i];
    Res r = { settled, rejected, settled_cents, fee_cents, bal_sum };
    return r;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "Usage: d5_audit <file> [reps]\n"); return 1; }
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
           r.settled, r.rejected, r.settled_cents, r.fee_cents, r.bal_sum, ms);
    return 0;
}
