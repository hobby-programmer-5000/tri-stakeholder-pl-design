import java.util.concurrent.*;

public class D4Concurrent {
    static long runOnce() throws Exception {
        final int PARTS = 6;
        final long ITEMS = 2_000_000L;
        final long MOD_PM = 2_147_483_647L;
        long[] out = new long[PARTS];
        Thread[] threads = new Thread[PARTS];
        for (int tid = 0; tid < PARTS; tid++) {
            final int id = tid;
            threads[tid] = new Thread(() -> {
                long acc = 0;
                for (long i = 0; i < ITEMS; i++) {
                    long x = ((id + 1L) * 1_000_003L + i * 7L + 1L) % MOD_PM;
                    if (x == 0) x = 1;
                    for (int r = 0; r < 10; r++) x = (x * 48271L) % MOD_PM;
                    acc += (x % 1009L);
                }
                out[id] = acc;
            });
            threads[tid].start();
        }
        long total = 0;
        for (int i = 0; i < PARTS; i++) {
            threads[i].join();
            total += out[i];
        }
        return total;
    }

    public static void main(String[] args) throws Exception {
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
