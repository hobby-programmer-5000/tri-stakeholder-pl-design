import fs from 'node:fs';
import { performance } from 'node:perf_hooks';

function runOnce(path) {
  const data = fs.readFileSync(path, 'utf8');
  const maxLat = new Map();
  let valid = 0, errs = 0, totalBytes = 0;
  let pos = 0;
  const n = data.length;

  while (pos < n) {
    let nl = data.indexOf('\n', pos);
    if (nl === -1) nl = n;
    let end = nl;
    if (end > pos && data.charCodeAt(end - 1) === 13) end--;
    if (end > pos) {
      const p1 = data.indexOf('|', pos);
      const p2 = data.indexOf('|', p1 + 1);
      const p3 = data.indexOf('|', p2 + 1);
      const p4 = data.indexOf('|', p3 + 1);
      const p5 = data.indexOf('|', p4 + 1);
      if (p5 !== -1 && p5 < end) {
        const status = parseInt(data.slice(p3 + 1, p4), 10);
        if (status >= 200 && status < 600) {
          const lat = parseInt(data.slice(p4 + 1, p5), 10);
          const bsz = parseInt(data.slice(p5 + 1, end), 10);
          valid++;
          if (status >= 500) errs++;
          totalBytes += bsz;
          const key = data.slice(p1 + 1, p3);
          const prev = maxLat.get(key);
          if (prev === undefined || lat > prev) maxLat.set(key, lat);
        }
      }
    }
    pos = nl + 1;
  }
  let sumMax = 0;
  for (const v of maxLat.values()) sumMax += v;
  return [valid, errs, totalBytes, sumMax, maxLat.size];
}

const path = process.argv[2];
if (!path) process.exit(1);
const reps = Math.max(1, parseInt(process.argv[3] ?? '1', 10) || 1);
let r = [0, 0, 0, 0, 0];
if (reps > 1) r = runOnce(path);
const t0 = performance.now();
for (let i = 0; i < reps; i++) r = runOnce(path);
const ms = (performance.now() - t0) / reps;
console.log(`RESULT=${r[0]}:${r[1]}:${r[2]}:${r[3]}:${r[4]} WARM_MS=${ms.toFixed(4)}`);
