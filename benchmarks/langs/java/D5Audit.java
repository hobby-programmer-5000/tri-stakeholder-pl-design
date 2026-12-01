import java.io.BufferedReader;
import java.io.FileReader;
import java.util.Arrays;

public class D5Audit {
    static long parseI64(String s, int start, int end) {
        int i = start;
        boolean neg = false;
        if (i < end && s.charAt(i) == '-') { neg = true; i++; }
        long v = 0;
        for (; i < end; i++) {
            char c = s.charAt(i);
            if (c >= '0' && c <= '9') v = v * 10 + (c - '0');
        }
        return neg ? -v : v;
    }

    static long[] runOnce(String path) throws Exception {
        long[] bal = new long[1000];
        long[] daily = new long[1000];
        Arrays.fill(bal, 1_000_000L);
        long settled = 0, rejected = 0, settledCents = 0, feeCents = 0;

        try (BufferedReader br = new BufferedReader(new FileReader(path), 65536)) {
            String line;
            while ((line = br.readLine()) != null) {
                int p1 = line.indexOf('|'); if (p1 < 0) continue;
                int p2 = line.indexOf('|', p1 + 1);
                int p3 = line.indexOf('|', p2 + 1);
                int p4 = line.indexOf('|', p3 + 1);
                int p5 = line.indexOf('|', p4 + 1);
                if (p5 < 0) continue;
                int acct = (int) parseI64(line, p1 + 1, p2);
                int tier = (int) parseI64(line, p2 + 1, p3);
                long amt = parseI64(line, p3 + 1, p4);
                long bps = parseI64(line, p4 + 1, p5);
                int act = (int) parseI64(line, p5 + 1, line.length());

                if (amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000) {
                    rejected++; continue;
                }
                long fee = (amt * bps + 5000L) / 10000L;
                if (act == 0) {
                    bal[acct] = Math.addExact(bal[acct], amt - fee);
                    settled++; settledCents += amt; feeCents += fee;
                } else {
                    long limit = (tier == 1) ? 500_000L : 150_000L;
                    if (daily[acct] + amt > limit || amt + fee > bal[acct]) {
                        rejected++; continue;
                    }
                    bal[acct] = Math.subtractExact(bal[acct], amt + fee);
                    daily[acct] += amt;
                    settled++; settledCents += amt; feeCents += fee;
                }
            }
        }
        long balSum = 0;
        for (long b : bal) balSum += b;
        return new long[]{settled, rejected, settledCents, feeCents, balSum};
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 1) System.exit(1);
        String path = args[0];
        int reps = (args.length > 1) ? Math.max(1, Integer.parseInt(args[1])) : 1;
        long[] r = new long[5];
        if (reps > 1) r = runOnce(path);
        long t0 = System.nanoTime();
        for (int i = 0; i < reps; i++) r = runOnce(path);
        long t1 = System.nanoTime();
        double ms = (t1 - t0) / 1e6 / reps;
        System.out.printf("RESULT=%d:%d:%d:%d:%d WARM_MS=%.4f%n", r[0], r[1], r[2], r[3], r[4], ms);
    }
}
