# Five-Domain Unbiased Benchmark Specification (`D1`–`D5`)

All 12 implementations (`C`, `C++`, `Rust`, `Zig`, `C#`, `Go`, `Swift`, `Java 25`, `Node.js`, `Bun`, `Python`, and `VeriSpec`) implement the exact same algorithmic specifications using only standard language libraries (no third-party C/SIMD/NumPy accelerators) and must output **bit-for-bit identical checksums** on every domain.

Every executable/script accepts:
- Positional arg 1 (for `D3` and `D5`): path to dataset file (`bench_logs.txt` or `bench_ledger.txt`).
- Optional final arg: `warm_reps` (default `1`). In cold mode (`warm_reps=1`), run once and print:
  `RESULT=<checksum> WARM_MS=<ms>`
  In warm mode (`warm_reps>1`), run `1` untimed warmup pass followed by `warm_reps` timed passes and report median/mean per-pass ms in `WARM_MS=<ms>` alongside `RESULT=<checksum>` from the last pass.

## D1 — Numerical Compute (`D1_compute`)
- 2D 5-point heat diffusion stencil on `N = 256` (`256 x 256 = 65,536` `f64` cells), `STEPS = 300`.
- Init: `u[i] = 0.0`, boundary row `r = 0` set to `((c * 7) % 100) * 0.5`, center `2x2` (`r in {127, 128}, c in {127, 128}`) set to `1000.0`. `v` initialized identically to `u` so Dirichlet boundaries stay intact.
- Each step: for `r = 1..254`, `c = 1..254`:
  `v[r*N+c] = u[r*N+c] + 0.2 * (u[(r-1)*N+c] + u[(r+1)*N+c] + u[r*N+c-1] + u[r*N+c+1] - 4.0 * u[r*N+c])`, then swap buffers `u <-> v`.
- Output checksum: `round(sum(u) * 100.0)` as 64-bit integer.

## D2 — Data Structures & Memory (`D2_data`)
- Deterministic 31-bit LCG: `s = (s * 1103515245 + 12345) & 0x7fffffff`, starting `s = 42` (exact integer arithmetic `< 2^53`, unbiased for JS/Python/native).
- Build directed weighted graph with `V = 15,000` nodes, `E = 90,000` edges `(u = next() % V, v = next() % V, w = (next() % 1000) + 1)`.
- Perform `100,000` HashMap updates (`k = next() % 25000`, `map[k] = map.get(k, 0) + (next() % 100)`), then sum `map.get(k, 0)` for `k = 0..24999`.
- Run binary min-heap Dijkstra from `6` sources (`0, 2500, 5000, 7500, 10000, 12500`) and sum all reachable finite shortest distances.
- Output checksum: `(total_dist + map_sum) % 1000000007`.

## D3 — Structured Log Streaming I/O (`D3_io`)
- Stream `data/bench_logs.txt` (`300,000` lines, format: `ts|region|service|status|latency_us|bytes`).
- Filter `200 <= status < 600`; aggregate per `(region, service)` group (keyed via FNV-1a 64-bit or string key): track `valid_lines`, `err_lines` (`status >= 500`), `total_bytes`, and per-group `max_latency`.
- Output checksum: `<valid_lines>:<err_lines>:<total_bytes>:<sum_group_max_lat>:<distinct_groups>`.

## D4 — Multi-Core Concurrency (`D4_concurrent`)
- `PARTITIONS = 6` parallel workers (matching host 6 physical cores), `ITEMS_PER_PART = 2,000,000`.
- For partition `tid in 0..5`, for `i in 0..ITEMS_PER_PART-1`:
  `x = ((tid + 1) * 1000003 + i * 7 + 1) % 2147483647` (if `0`, set `1`);
  repeat `10` rounds: `x = (x * 48271) % 2147483647` (Park-Miller MINSTD; max product `~1.03e14 < 2^53`, zero overflow in `i64` and IEEE-754 `Number`).
  Accumulate `part_sum[tid] += (x % 1009)`.
- Output checksum: `sum(part_sum[0..5])`.

## D5 — Auditable Financial Settlement Engine (`D5_audit`)
- Stream `data/bench_ledger.txt` (`150,000` lines, format: `tx_id|acct_id|tier|amount_cents|fee_bps|action`).
- `1,000` accounts (`0..999`), each initialized with `balance = 1,000,000` cents (`$10,000.00`), `daily_used = 0`.
- Rules (strict exact integer cents, zero floating-point):
  - Reject (`code 1`) if `amount <= 0` or `fee_bps < 0` or `fee_bps > 1000`.
  - Half-up fee: `fee = (amount * fee_bps + 5000) // 10000`.
  - If `action == 0` (deposit): `balance += amount - fee`.
  - Else (`action == 1` withdraw or `2` transfer):
    - Daily limit: `500,000` if `tier == 1` else `150,000`.
    - Reject (`code 2`) if `daily_used + amount > limit`.
    - Reject (`code 3`) if `amount + fee > balance`.
    - Otherwise `balance -= (amount + fee)`, `daily_used += amount`.
  - Invariant: `balance >= 0` after every transaction.
- Output checksum: `<settled>:<rejected>:<total_settled_cents>:<total_fee_cents>:<final_balance_sum>`.
