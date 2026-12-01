using System.Diagnostics;

static long RunOnce()
{
    const int PARTS = 6;
    const long ITEMS = 2_000_000L;
    const long MOD_PM = 2_147_483_647L;
    long[] outArr = new long[PARTS];

    Parallel.For(0, PARTS, tid =>
    {
        long acc = 0;
        for (long i = 0; i < ITEMS; i++)
        {
            long x = ((tid + 1L) * 1_000_003L + i * 7L + 1L) % MOD_PM;
            if (x == 0) x = 1;
            for (int r = 0; r < 10; r++) x = (x * 48271L) % MOD_PM;
            acc += (x % 1009L);
        }
        outArr[tid] = acc;
    });

    long total = 0;
    for (int i = 0; i < PARTS; i++) total += outArr[i];
    return total;
}

int reps = args.Length > 0 && int.TryParse(args[0], out int n) && n > 1 ? n : 1;
long res = 0;
if (reps > 1) res = RunOnce();
var sw = Stopwatch.StartNew();
for (int i = 0; i < reps; i++) res = RunOnce();
sw.Stop();
double ms = sw.Elapsed.TotalMilliseconds / reps;
Console.WriteLine($"RESULT={res} WARM_MS={ms:F4}");
