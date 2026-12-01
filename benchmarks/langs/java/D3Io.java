import java.io.BufferedReader;
import java.io.FileReader;
import java.util.HashMap;

public class D3Io {
    static long parseI64(String s, int start, int end) {
        long v = 0;
        for (int i = start; i < end; i++) {
            char c = s.charAt(i);
            if (c >= '0' && c <= '9') v = v * 10 + (c - '0');
        }
        return v;
    }

    static long[] runOnce(String path) throws Exception {
        HashMap<String, Long> maxLat = new HashMap<>(64);
        long valid = 0, errs = 0, totalBytes = 0;
        try (BufferedReader br = new BufferedReader(new FileReader(path), 65536)) {
            String line;
            while ((line = br.readLine()) != null) {
                int p1 = line.indexOf('|'); if (p1 < 0) continue;
                int p2 = line.indexOf('|', p1 + 1);
                int p3 = line.indexOf('|', p2 + 1);
                int p4 = line.indexOf('|', p3 + 1);
                int p5 = line.indexOf('|', p4 + 1);
                if (p5 < 0) continue;
                long status = parseI64(line, p3 + 1, p4);
                if (status < 200 || status >= 600) continue;
                long lat = parseI64(line, p4 + 1, p5);
                long bsz = parseI64(line, p5 + 1, line.length());
                valid++;
                if (status >= 500) errs++;
                totalBytes += bsz;
                String key = line.substring(p1 + 1, p3);
                Long prev = maxLat.get(key);
                if (prev == null || lat > prev) maxLat.put(key, lat);
            }
        }
        long sumMax = 0;
        for (long v : maxLat.values()) sumMax += v;
        return new long[]{valid, errs, totalBytes, sumMax, maxLat.size()};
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
