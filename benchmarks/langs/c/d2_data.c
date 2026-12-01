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

static inline int64_t lcg_next(int64_t *s) {
    *s = (*s * 1103515245LL + 12345LL) & 0x7fffffffLL;
    return *s;
}

typedef struct { uint64_t *k; int64_t *v; uint8_t *st; int64_t cap; int64_t len; } Map;
static inline uint64_t h64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
static Map map_new(int64_t cap) {
    int64_t c = 16; while (c < cap * 2) c <<= 1;
    Map m = { malloc((size_t)c*sizeof(uint64_t)), malloc((size_t)c*sizeof(int64_t)), calloc((size_t)c,1), c, 0 };
    return m;
}
static void map_put(Map *m, uint64_t key, int64_t val) {
    if ((m->len + 1) * 10 >= m->cap * 7) {
        int64_t oc = m->cap, nc = oc << 1;
        uint64_t *ok = m->k; int64_t *ov = m->v; uint8_t *os = m->st;
        m->k = malloc((size_t)nc*sizeof(uint64_t));
        m->v = malloc((size_t)nc*sizeof(int64_t));
        m->st = calloc((size_t)nc, 1); m->cap = nc;
        uint64_t mask = (uint64_t)(nc - 1);
        for (int64_t i = 0; i < oc; i++) if (os[i]) {
            uint64_t idx = h64(ok[i]) & mask;
            while (m->st[idx]) idx = (idx + 1) & mask;
            m->k[idx] = ok[i]; m->v[idx] = ov[i]; m->st[idx] = 1;
        }
        free(ok); free(ov); free(os);
    }
    uint64_t mask = (uint64_t)(m->cap - 1), idx = h64(key) & mask;
    while (m->st[idx]) {
        if (m->k[idx] == key) { m->v[idx] = val; return; }
        idx = (idx + 1) & mask;
    }
    m->k[idx] = key; m->v[idx] = val; m->st[idx] = 1; m->len++;
}
static int64_t map_get(const Map *m, uint64_t key) {
    uint64_t mask = (uint64_t)(m->cap - 1), idx = h64(key) & mask;
    while (m->st[idx]) {
        if (m->k[idx] == key) return m->v[idx];
        idx = (idx + 1) & mask;
    }
    return 0;
}

static int64_t run_once(void) {
    const int64_t V = 15000, E = 90000, INF = 1000000000000LL;
    int64_t *head = malloc((size_t)V * sizeof(int64_t));
    int64_t *to = malloc((size_t)E * sizeof(int64_t));
    int64_t *wt = malloc((size_t)E * sizeof(int64_t));
    int64_t *nxt = malloc((size_t)E * sizeof(int64_t));
    for (int64_t i = 0; i < V; i++) head[i] = -1;

    int64_t s = 42;
    for (int64_t i = 0; i < E; i++) {
        int64_t u = lcg_next(&s) % V;
        int64_t v = lcg_next(&s) % V;
        int64_t w = (lcg_next(&s) % 1000) + 1;
        to[i] = v; wt[i] = w; nxt[i] = head[u]; head[u] = i;
    }

    Map m = map_new(32768);
    for (int64_t i = 0; i < 100000; i++) {
        uint64_t k = (uint64_t)(lcg_next(&s) % 25000);
        int64_t inc = lcg_next(&s) % 100;
        map_put(&m, k, map_get(&m, k) + inc);
    }
    int64_t map_sum = 0;
    for (uint64_t k = 0; k < 25000; k++) map_sum += map_get(&m, k);
    free(m.k); free(m.v); free(m.st);

    int64_t sources[6] = {0, 2500, 5000, 7500, 10000, 12500};
    int64_t *dist = malloc((size_t)V * sizeof(int64_t));
    int64_t hcap = 262144;
    int64_t *hd = malloc((size_t)hcap * sizeof(int64_t));
    int64_t *hu = malloc((size_t)hcap * sizeof(int64_t));
    int64_t total_dist = 0;

    for (int si = 0; si < 6; si++) {
        for (int64_t i = 0; i < V; i++) dist[i] = INF;
        int64_t src = sources[si];
        dist[src] = 0;
        int64_t hlen = 0;
        hd[hlen] = 0; hu[hlen] = src; hlen++;
        while (hlen > 0) {
            int64_t d = hd[0], u = hu[0];
            hlen--;
            if (hlen > 0) {
                hd[0] = hd[hlen]; hu[0] = hu[hlen];
                int64_t idx = 0;
                while (1) {
                    int64_t l = idx * 2 + 1, r = l + 1, sm = idx;
                    if (l < hlen && hd[l] < hd[sm]) sm = l;
                    if (r < hlen && hd[r] < hd[sm]) sm = r;
                    if (sm == idx) break;
                    int64_t td = hd[idx], tu = hu[idx];
                    hd[idx] = hd[sm]; hu[idx] = hu[sm];
                    hd[sm] = td; hu[sm] = tu;
                    idx = sm;
                }
            }
            if (d > dist[u]) continue;
            for (int64_t e = head[u]; e != -1; e = nxt[e]) {
                int64_t v = to[e], nd = d + wt[e];
                if (nd < dist[v]) {
                    dist[v] = nd;
                    if (hlen >= hcap) {
                        hcap *= 2;
                        hd = realloc(hd, (size_t)hcap * sizeof(int64_t));
                        hu = realloc(hu, (size_t)hcap * sizeof(int64_t));
                    }
                    int64_t pos = hlen++;
                    hd[pos] = nd; hu[pos] = v;
                    while (pos > 0) {
                        int64_t p = (pos - 1) / 2;
                        if (hd[p] <= hd[pos]) break;
                        int64_t td = hd[p], tu = hu[p];
                        hd[p] = hd[pos]; hu[p] = hu[pos];
                        hd[pos] = td; hu[pos] = tu;
                        pos = p;
                    }
                }
            }
        }
        for (int64_t i = 0; i < V; i++) if (dist[i] < INF) total_dist += dist[i];
    }
    free(head); free(to); free(wt); free(nxt); free(dist); free(hd); free(hu);
    return (total_dist + map_sum) % 1000000007LL;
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
