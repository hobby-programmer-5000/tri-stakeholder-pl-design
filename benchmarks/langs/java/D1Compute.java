public class D1Compute {
    static long runOnce() {
        final int N = 256;
        final int STEPS = 300;
        double[] u = new double[N * N];
        double[] v = new double[N * N];
        for (int c = 0; c < N; c++) {
            double val = ((c * 7) % 100) * 0.5;
            u[c] = val;
            v[c] = val;
        }
        int[] hot = {127, 128};
        for (int r : hot) {
            for (int c : hot) {
                u[r * N + c] = 1000.0;
                v[r * N + c] = 1000.0;
            }
        }
        for (int s = 0; s < STEPS; s++) {
            for (int r = 1; r < N - 1; r++) {
                int row = r * N;
                for (int c = 1; c < N - 1; c++) {
                    int idx = row + c;
                    double center = u[idx];
                    v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
                }
            }
            double[] tmp = u; u = v; v = tmp;
        }
        double sum = 0.0;
        for (double x : u) sum += x;
        return (long) (sum * 100.0 + 0.5);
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
