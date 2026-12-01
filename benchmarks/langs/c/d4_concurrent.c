#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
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
#include <pthread.h>
#include <time.h>
static int64_t now_ns(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000000LL + ts.tv_nsec;
}
#endif

#define PARTS 6
#define ITEMS 2000000LL

typedef struct { int64_t tid; int64_t out; } Arg;

#ifdef _WIN32
static DWORD WINAPI worker(LPVOID raw)
#else
static void* worker(void *raw)
#endif
{
    Arg *a = (Arg*)raw;
    int64_t tid = a->tid;
    int64_t acc = 0;
    for (int64_t i = 0; i < ITEMS; i++) {
        int64_t x = ((tid + 1) * 1000003LL + i * 7LL + 1LL) % 2147483647LL;
        if (x == 0) x = 1;
        for (int r = 0; r < 10; r++) x = (x * 48271LL) % 2147483647LL;
        acc += (x % 1009LL);
    }
    a->out = acc;
    return 0;
}

static int64_t run_once(void) {
    Arg args[PARTS];
#ifdef _WIN32
    HANDLE th[PARTS];
    for (int i = 0; i < PARTS; i++) {
        args[i].tid = i; args[i].out = 0;
        th[i] = CreateThread(NULL, 0, worker, &args[i], 0, NULL);
    }
    WaitForMultipleObjects(PARTS, th, TRUE, INFINITE);
    for (int i = 0; i < PARTS; i++) CloseHandle(th[i]);
#else
    pthread_t th[PARTS];
    for (int i = 0; i < PARTS; i++) {
        args[i].tid = i; args[i].out = 0;
        pthread_create(&th[i], NULL, worker, &args[i]);
    }
    for (int i = 0; i < PARTS; i++) pthread_join(th[i], NULL);
#endif
    int64_t total = 0;
    for (int i = 0; i < PARTS; i++) total += args[i].out;
    return total;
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
