#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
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

static int64_t run_once(void) {
    const int N = 256;
    const int STEPS = 300;
    double *u = (double*)calloc((size_t)(N * N), sizeof(double));
    double *v = (double*)calloc((size_t)(N * N), sizeof(double));
    for (int c = 0; c < N; c++) {
        double val = (double)((c * 7) % 100) * 0.5;
        u[c] = val;
        v[c] = val;
    }
    u[127 * N + 127] = 1000.0; u[127 * N + 128] = 1000.0;
    u[128 * N + 127] = 1000.0; u[128 * N + 128] = 1000.0;
    v[127 * N + 127] = 1000.0; v[127 * N + 128] = 1000.0;
    v[128 * N + 127] = 1000.0; v[128 * N + 128] = 1000.0;

    for (int s = 0; s < STEPS; s++) {
        for (int r = 1; r < N - 1; r++) {
            int row = r * N;
            for (int c = 1; c < N - 1; c++) {
                int idx = row + c;
                double center = u[idx];
                v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
            }
        }
        double *tmp = u; u = v; v = tmp;
    }
    double sum = 0.0;
    for (int i = 0; i < N * N; i++) sum += u[i];
    free(u); free(v);
    return (int64_t)(sum * 100.0 + 0.5);
}

int main(int argc, char **argv) {
    int reps = (argc > 1) ? atoi(argv[1]) : 1;
    if (reps < 1) reps = 1;
    int64_t res = 0;
    if (reps > 1) res = run_once();
    int64_t t0 = now_ns();
    for (int i = 0; i < reps; i++) res = run_once();
    int64_t t1 = now_ns();
    double ms = (double)(t1 - t0) / 1e6 / (double)reps;
    printf("RESULT=%" PRId64 " WARM_MS=%.4f\n", res, ms);
    return 0;
}
