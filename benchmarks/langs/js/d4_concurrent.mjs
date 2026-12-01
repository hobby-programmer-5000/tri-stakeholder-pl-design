import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';

const PARTS = 6;
const ITEMS = 2000000;
const MOD_PM = 2147483647;

if (!isMainThread) {
  const tid = workerData.tid;
  let acc = 0;
  const base = (tid + 1) * 1000003 + 1;
  for (let i = 0; i < ITEMS; i++) {
    let x = (base + i * 7) % MOD_PM;
    if (x === 0) x = 1;
    for (let r = 0; r < 10; r++) {
      x = (x * 48271) % MOD_PM;
    }
    acc += (x % 1009);
  }
  parentPort.postMessage(acc);
} else {
  const selfPath = fileURLToPath(import.meta.url);
  const runOnce = async () => {
    const promises = [];
    for (let tid = 0; tid < PARTS; tid++) {
      promises.push(new Promise((resolve, reject) => {
        const w = new Worker(selfPath, { workerData: { tid } });
        w.on('message', resolve);
        w.on('error', reject);
      }));
    }
    const vals = await Promise.all(promises);
    let total = 0;
    for (const v of vals) total += v;
    return total;
  };

  const reps = Math.max(1, parseInt(process.argv[2] ?? '1', 10) || 1);
  let res = 0;
  if (reps > 1) res = await runOnce();
  const t0 = performance.now();
  for (let i = 0; i < reps; i++) res = await runOnce();
  const ms = (performance.now() - t0) / reps;
  console.log(`RESULT=${res} WARM_MS=${ms.toFixed(4)}`);
}
