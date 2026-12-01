import java.util.Arrays;
import java.util.HashMap;

public class D2Data {
    static long lcgNext(long[] s) {
        s[0] = (s[0] * 1103515245L + 12345L) & 0x7fffffffL;
        return s[0];
    }

    static long runOnce() {
        final int V = 15000, E = 90000;
        final long INF = 1_000_000_000_000L;
        int[] head = new int[V];
        Arrays.fill(head, -1);
        int[] to = new int[E];
        long[] wt = new long[E];
        int[] nxt = new int[E];

        long[] s = {42L};
        for (int i = 0; i < E; i++) {
            int u = (int) (lcgNext(s) % V);
            int v = (int) (lcgNext(s) % V);
            long w = (lcgNext(s) % 1000) + 1;
            to[i] = v; wt[i] = w; nxt[i] = head[u]; head[u] = i;
        }

        HashMap<Long, Long> mp = new HashMap<>(49152);
        for (int i = 0; i < 100000; i++) {
            long k = lcgNext(s) % 25000;
            long inc = lcgNext(s) % 100;
            mp.merge(k, inc, Long::sum);
        }
        long mapSum = 0;
        for (long k = 0; k < 25000; k++) {
            Long val = mp.get(k);
            if (val != null) mapSum += val;
        }

        long[] dist = new long[V];
        long[] hd = new long[262144];
        int[] hu = new int[262144];
        long totalDist = 0;

        for (int si = 0; si < 6; si++) {
            Arrays.fill(dist, INF);
            int src = si * 2500;
            dist[src] = 0;
            int hlen = 0;
            hd[hlen] = 0; hu[hlen] = src; hlen++;
            while (hlen > 0) {
                long d = hd[0]; int u = hu[0];
                hlen--;
                if (hlen > 0) {
                    hd[0] = hd[hlen]; hu[0] = hu[hlen];
                    int idx = 0;
                    while (true) {
                        int l = idx * 2 + 1, r = l + 1, sm = idx;
                        if (l < hlen && hd[l] < hd[sm]) sm = l;
                        if (r < hlen && hd[r] < hd[sm]) sm = r;
                        if (sm == idx) break;
                        long td = hd[idx]; int tu = hu[idx];
                        hd[idx] = hd[sm]; hu[idx] = hu[sm];
                        hd[sm] = td; hu[sm] = tu;
                        idx = sm;
                    }
                }
                if (d > dist[u]) continue;
                for (int e = head[u]; e != -1; e = nxt[e]) {
                    int v = to[e];
                    long nd = d + wt[e];
                    if (nd < dist[v]) {
                        dist[v] = nd;
                        if (hlen >= hd.length) {
                            hd = Arrays.copyOf(hd, hd.length * 2);
                            hu = Arrays.copyOf(hu, hu.length * 2);
                        }
                        int pos = hlen++;
                        hd[pos] = nd; hu[pos] = v;
                        while (pos > 0) {
                            int p = (pos - 1) >>> 1;
                            if (hd[p] <= hd[pos]) break;
                            long td = hd[p]; int tu = hu[p];
                            hd[p] = hd[pos]; hu[p] = hu[pos];
                            hd[pos] = td; hu[pos] = tu;
                            pos = p;
                        }
                    }
                }
            }
            for (long dv : dist) if (dv < INF) totalDist += dv;
        }
        return (totalDist + mapSum) % 1_000_000_007L;
    }

    public static void main(String[] args) {
        int reps = (args.length > 0) ? Math.max(1, Integer.parseInt(args[0])) : 1;
        long res = 0;
        if (reps > 1) res = runOnce();
        long t0 = System.nanoTime();
        for (int i = 0; i < reps; i++) res = runOnce();
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6 / reps;
        System.out.printf("RESULT=%d WARM_MS=%.4f%n", res, ms);
    }
}
