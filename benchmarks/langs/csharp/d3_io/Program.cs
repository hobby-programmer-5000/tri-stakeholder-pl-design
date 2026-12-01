using System.Diagnostics;

static long ParseI64(ReadOnlySpan<char> sp)
{
    long v = 0;
    for (int i = 0; i < sp.Length; i++)
    {
        char c = sp[i];
        if (c >= '0' && c <= '9') v = v * 10 + (c - '0');
    }
    return v;
}

static ulong Fnv1a(ReadOnlySpan<char> sp)
{
    ulong h = 14695981039346656037UL;
    for (int i = 0; i < sp.Length; i++)
    {
        h ^= (byte)sp[i];
        h *= 1099511628211UL;
    }
    return h;
}

static (long, long, long, long, long) RunOnce(string path)
{
    var maxLat = new Dictionary<ulong, long>(64);
    long valid = 0, errs = 0, totalBytes = 0;
    using var sr = new StreamReader(path, System.Text.Encoding.UTF8, false, 65536);
    string? line;
    while ((line = sr.ReadLine()) != null)
    {
        ReadOnlySpan<char> sp = line.AsSpan();
        int p1 = sp.IndexOf('|'); if (p1 < 0) continue;
        var rest = sp[(p1 + 1)..];
        int p2 = rest.IndexOf('|');
        var reg = rest[..p2]; rest = rest[(p2 + 1)..];
        int p3 = rest.IndexOf('|');
        var svc = rest[..p3]; rest = rest[(p3 + 1)..];
        int p4 = rest.IndexOf('|');
        long status = ParseI64(rest[..p4]);
        if (status < 200 || status >= 600) continue;
        rest = rest[(p4 + 1)..];
        int p5 = rest.IndexOf('|');
        long lat = ParseI64(rest[..p5]);
        long bsz = ParseI64(rest[(p5 + 1)..]);

        valid++;
        if (status >= 500) errs++;
        totalBytes += bsz;
        ulong kh = (Fnv1a(reg) * 1099511628211UL) ^ Fnv1a(svc);
        if (!maxLat.TryGetValue(kh, out long prev) || lat > prev) maxLat[kh] = lat;
    }
    long sumMax = 0;
    foreach (var v in maxLat.Values) sumMax += v;
    return (valid, errs, totalBytes, sumMax, maxLat.Count);
}

if (args.Length < 1) return 1;
string path = args[0];
int reps = args.Length > 1 && int.TryParse(args[1], out int n) && n > 1 ? n : 1;
(long v, long e, long b, long sm, long g) res = default;
if (reps > 1) res = RunOnce(path);
var sw = Stopwatch.StartNew();
for (int i = 0; i < reps; i++) res = RunOnce(path);
sw.Stop();
double ms = sw.Elapsed.TotalMilliseconds / reps;
Console.WriteLine($"RESULT={res.v}:{res.e}:{res.b}:{res.sm}:{res.g} WARM_MS={ms:F4}");
return 0;
