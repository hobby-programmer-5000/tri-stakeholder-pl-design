import { performance } from 'node:perf_hooks';

function runOnce() {
  const N = 256;
  const STEPS = 300;
  let u = new Float64Array(N * N);
  let v = new Float64Array(N * N);
  for (let c = 0; c < N; c++) {
    const val = ((c * 7) % 100) * 0.5;
    u[c] = val;
    v[c] = val;
  }
  u[127 * N + 127] = 1000.0; u[127 * N + 128] = 1000.0;
  u[128 * N + 127] = 1000.0; u[128 * N + 128] = 1000.0;
  v[127 * N + 127] = 1000.0; v[127 * N + 128] = 1000.0;
  v[128 * N + 127] = 1000.0; v[128 * N + 128] = 1000.0;

  for (let s = 0; s < STEPS; s++) {
    for (let r = 1; r < N - 1; r++) {
      const row = r * N;
      for (let c = 1; c < N - 1; c++) {
        const idx = row + c;
        const center = u[idx];
        v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
      }
    }
    const tmp = u; u = v; v = tmp;
  }
  let sum = 0.0;
  for (let i = 0; i < N * N; i++) sum += u[i];
  return Math.trunc(sum * 100.0 + 0.5);
}

const reps = Math.max(1, parseInt(process.argv[2] ?? '1', 10) || 1);
let res = 0;
if (reps > 1) res = runOnce();
const t0 = performance.now();
for (let i = 0; i < reps; i++) res = runOnce();
const ms = (performance.now() - t0) / reps;
console.log(`RESULT=${res} WARM_MS=${ms.toFixed(4)}`);
