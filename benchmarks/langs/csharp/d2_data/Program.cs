using System.Diagnostics;

static long LcgNext(ref long s)
{
    s = (s * 1103515245L + 12345L) & 0x7fffffffL;
    return s;
}

static long RunOnce()
{
    const int V = 15000, E = 90000;
    const long INF = 1_000_000_000_000L;
    int[] head = new int[V];
    Array.Fill(head, -1);
    int[] to = new int[E];
    long[] wt = new long[E];
    int[] nxt = new int[E];

    long s = 42;
    for (int i = 0; i < E; i++)
    {
        int u = (int)(LcgNext(ref s) % V);
        int v = (int)(LcgNext(ref s) % V);
        long w = (LcgNext(ref s) % 1000) + 1;
        to[i] = v; wt[i] = w; nxt[i] = head[u]; head[u] = i;
    }

    var mp = new Dictionary<ulong, long>(32768);
    for (int i = 0; i < 100000; i++)
    {
        ulong k = (ulong)(LcgNext(ref s) % 25000);
        long inc = LcgNext(ref s) % 100;
        mp[k] = mp.GetValueOrDefault(k) + inc;
    }
    long mapSum = 0;
    for (ulong k = 0; k < 25000; k++) mapSum += mp.GetValueOrDefault(k);

    long[] dist = new long[V];
    var pq = new PriorityQueue<int, long>(65536);
    long totalDist = 0;
    for (int si = 0; si < 6; si++)
    {
        Array.Fill(dist, INF);
        int src = si * 2500;
        dist[src] = 0;
        pq.Clear();
        pq.Enqueue(src, 0);
        while (pq.TryDequeue(out int u, out long d))
        {
            if (d > dist[u]) continue;
            for (int e = head[u]; e != -1; e = nxt[e])
            {
                int v = to[e];
                long nd = d + wt[e];
                if (nd < dist[v])
                {
                    dist[v] = nd;
                    pq.Enqueue(v, nd);
                }
            }
        }
        for (int i = 0; i < V; i++) if (dist[i] < INF) totalDist += dist[i];
    }
    return (totalDist + mapSum) % 1_000_000_007L;
}

int reps = args.Length > 0 && int.TryParse(args[0], out int n) && n > 1 ? n : 1;
long res = 0;
if (reps > 1) res = RunOnce();
var sw = Stopwatch.StartNew();
for (int i = 0; i < reps; i++) res = RunOnce();
sw.Stop();
double ms = sw.Elapsed.TotalMilliseconds / reps;
Console.WriteLine($"RESULT={res} WARM_MS={ms:F4}");
