using System.Diagnostics;

static long ParseI64(ReadOnlySpan<char> sp)
{
    int i = 0;
    bool neg = false;
    if (i < sp.Length && sp[i] == '-') { neg = true; i++; }
    long v = 0;
    for (; i < sp.Length; i++)
    {
        char c = sp[i];
        if (c >= '0' && c <= '9') v = v * 10 + (c - '0');
    }
    return neg ? -v : v;
}

static (long, long, long, long, long) RunOnce(string path)
{
    long[] bal = new long[1000];
    long[] daily = new long[1000];
    Array.Fill(bal, 1_000_000L);
    long settled = 0, rejected = 0, settledCents = 0, feeCents = 0;

    using var sr = new StreamReader(path, System.Text.Encoding.UTF8, false, 65536);
    string? line;
    while ((line = sr.ReadLine()) != null)
    {
        ReadOnlySpan<char> sp = line.AsSpan();
        int p1 = sp.IndexOf('|'); if (p1 < 0) continue;
        var rest = sp[(p1 + 1)..];
        int p2 = rest.IndexOf('|');
        int acct = (int)ParseI64(rest[..p2]); rest = rest[(p2 + 1)..];
        int p3 = rest.IndexOf('|');
        int tier = (int)ParseI64(rest[..p3]); rest = rest[(p3 + 1)..];
        int p4 = rest.IndexOf('|');
        long amt = ParseI64(rest[..p4]); rest = rest[(p4 + 1)..];
        int p5 = rest.IndexOf('|');
        long bps = ParseI64(rest[..p5]);
        int act = (int)ParseI64(rest[(p5 + 1)..]);

        if (amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000)
        {
            rejected++; continue;
        }
        long fee = (amt * bps + 5000L) / 10000L;
        if (act == 0)
        {
            checked { bal[acct] += (amt - fee); }
            settled++; settledCents += amt; feeCents += fee;
        }
        else
        {
            long limit = tier == 1 ? 500_000L : 150_000L;
            if (daily[acct] + amt > limit || amt + fee > bal[acct])
            {
                rejected++; continue;
            }
            checked { bal[acct] -= (amt + fee); }
            daily[acct] += amt;
            settled++; settledCents += amt; feeCents += fee;
        }
    }
    long balSum = 0;
    for (int i = 0; i < bal.Length; i++) balSum += bal[i];
    return (settled, rejected, settledCents, feeCents, balSum);
}

if (args.Length < 1) return 1;
string path = args[0];
int reps = args.Length > 1 && int.TryParse(args[1], out int n) && n > 1 ? n : 1;
(long s, long r, long sc, long fc, long bs) res = default;
if (reps > 1) res = RunOnce(path);
var sw = Stopwatch.StartNew();
for (int i = 0; i < reps; i++) res = RunOnce(path);
sw.Stop();
double ms = sw.Elapsed.TotalMilliseconds / reps;
Console.WriteLine($"RESULT={res.s}:{res.r}:{res.sc}:{res.fc}:{res.bs} WARM_MS={ms:F4}");
return 0;
