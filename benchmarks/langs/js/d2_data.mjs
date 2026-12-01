import { performance } from 'node:perf_hooks';

function runOnce() {
  const V = 15000, E = 90000, INF = 1e12;
  const head = new Int32Array(V).fill(-1);
  const to = new Int32Array(E);
  const wt = new Int32Array(E);
  const nxt = new Int32Array(E);

  let s = 42;
  const next = () => {
    s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff;
    return s;
  };

  for (let i = 0; i < E; i++) {
    const u = next() % V;
    const v = next() % V;
    const w = (next() % 1000) + 1;
    to[i] = v; wt[i] = w; nxt[i] = head[u]; head[u] = i;
  }

  const mp = new Map();
  for (let i = 0; i < 100000; i++) {
    const k = next() % 25000;
    const inc = next() % 100;
    mp.set(k, (mp.get(k) ?? 0) + inc);
  }
  let mapSum = 0;
  for (let k = 0; k < 25000; k++) mapSum += mp.get(k) ?? 0;

  const dist = new Float64Array(V);
  let hd = new Float64Array(262144);
  let hu = new Int32Array(262144);
  let totalDist = 0;

  for (let si = 0; si < 6; si++) {
    dist.fill(INF);
    const src = si * 2500;
    dist[src] = 0;
    let hlen = 0;
    hd[hlen] = 0; hu[hlen] = src; hlen++;
    while (hlen > 0) {
      const d = hd[0], u = hu[0];
      hlen--;
      if (hlen > 0) {
        hd[0] = hd[hlen]; hu[0] = hu[hlen];
        let idx = 0;
        while (true) {
          const l = idx * 2 + 1, r = l + 1;
          let sm = idx;
          if (l < hlen && hd[l] < hd[sm]) sm = l;
          if (r < hlen && hd[r] < hd[sm]) sm = r;
          if (sm === idx) break;
          const td = hd[idx], tu = hu[idx];
          hd[idx] = hd[sm]; hu[idx] = hu[sm];
          hd[sm] = td; hu[sm] = tu;
          idx = sm;
        }
      }
      if (d > dist[u]) continue;
      for (let e = head[u]; e !== -1; e = nxt[e]) {
        const v = to[e], nd = d + wt[e];
        if (nd < dist[v]) {
          dist[v] = nd;
          if (hlen >= hd.length) {
            const nhd = new Float64Array(hd.length * 2); nhd.set(hd); hd = nhd;
            const nhu = new Int32Array(hu.length * 2); nhu.set(hu); hu = nhu;
          }
          let pos = hlen++;
          hd[pos] = nd; hu[pos] = v;
          while (pos > 0) {
            const p = (pos - 1) >> 1;
            if (hd[p] <= hd[pos]) break;
            const td = hd[p], tu = hu[p];
            hd[p] = hd[pos]; hu[p] = hu[pos];
            hd[pos] = td; hu[pos] = tu;
            pos = p;
          }
        }
      }
    }
    for (let i = 0; i < V; i++) if (dist[i] < INF) totalDist += dist[i];
  }
  return (totalDist + mapSum) % 1000000007;
}

const reps = Math.max(1, parseInt(process.argv[2] ?? '1', 10) || 1);
let res = 0;
if (reps > 1) res = runOnce();
const t0 = performance.now();
for (let i = 0; i < reps; i++) res = runOnce();
const ms = (performance.now() - t0) / reps;
console.log(`RESULT=${res} WARM_MS=${ms.toFixed(4)}`);
