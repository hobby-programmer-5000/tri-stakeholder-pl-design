import fs from 'node:fs';
import { performance } from 'node:perf_hooks';

function runOnce(path) {
  const data = fs.readFileSync(path, 'utf8');
  const bal = new Float64Array(1000).fill(1000000);
  const daily = new Float64Array(1000);
  let settled = 0, rejected = 0, settledCents = 0, feeCents = 0;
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
        const acct = parseInt(data.slice(p1 + 1, p2), 10);
        const tier = parseInt(data.slice(p2 + 1, p3), 10);
        const amt = parseInt(data.slice(p3 + 1, p4), 10);
        const bps = parseInt(data.slice(p4 + 1, p5), 10);
        const act = parseInt(data.slice(p5 + 1, end), 10);
        if (amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000) {
          rejected++;
        } else {
          const fee = Math.floor((amt * bps + 5000) / 10000);
          if (act === 0) {
            bal[acct] += (amt - fee);
            settled++; settledCents += amt; feeCents += fee;
          } else {
            const limit = tier === 1 ? 500000 : 150000;
            if (daily[acct] + amt > limit || amt + fee > bal[acct]) {
              rejected++;
            } else {
              bal[acct] -= (amt + fee);
              daily[acct] += amt;
              settled++; settledCents += amt; feeCents += fee;
            }
          }
        }
      }
    }
    pos = nl + 1;
  }
  let balSum = 0;
  for (let i = 0; i < 1000; i++) balSum += bal[i];
  return [settled, rejected, settledCents, feeCents, balSum];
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
