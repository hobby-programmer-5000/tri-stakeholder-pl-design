using System.Diagnostics;

static long RunOnce()
{
    const int N = 256;
    const int STEPS = 300;
    double[] u = new double[N * N];
    double[] v = new double[N * N];
    for (int c = 0; c < N; c++)
    {
        double val = ((c * 7) % 100) * 0.5;
        u[c] = val;
        v[c] = val;
    }
    int[] hot = [127, 128];
    foreach (int r in hot)
        foreach (int c in hot)
            u[r * N + c] = v[r * N + c] = 1000.0;

    for (int s = 0; s < STEPS; s++)
    {
        for (int r = 1; r < N - 1; r++)
        {
            int row = r * N;
            for (int c = 1; c < N - 1; c++)
            {
                int idx = row + c;
                double center = u[idx];
                v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
            }
        }
        (u, v) = (v, u);
    }
    double sum = 0.0;
    for (int i = 0; i < u.Length; i++) sum += u[i];
    return (long)(sum * 100.0 + 0.5);
}

int reps = args.Length > 0 && int.TryParse(args[0], out int n) && n > 1 ? n : 1;
long res = 0;
if (reps > 1) res = RunOnce();
var sw = Stopwatch.StartNew();
for (int i = 0; i < reps; i++) res = RunOnce();
sw.Stop();
double ms = sw.Elapsed.TotalMilliseconds / reps;
Console.WriteLine($"RESULT={res} WARM_MS={ms:F4}");
