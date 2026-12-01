# Human Audit Card — Module `d4_concurrent`

- **Source:** `d4_concurrent.vs`
- **Functions:** `3` total (`1` pure, `2` effectful)
- **Contract Coverage (non-main):** `100.0%`
- **Unchecked Escape Blocks:** `0`
- **Working-Memory Mutable State Peak:** `2` (threshold `<= 7`, Crichton et al., 2021)

## Function Verification Surface

| Function | `@domain` | Declared Effects | Contracts (`req`/`ens`) | Mutable Vars | Cyclomatic | `unchecked` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `compute_partition` | `concurrent` | `[pure]` | `2/1` | `2` | `4` | `0` |
| `run_once` | `concurrent` | `[alloc, parallel]` | `0/1` | `1` | `3` | `0` |
| `main` | `concurrent` | `[alloc, parallel, io]` | `0/0` | `2` | `5` | `0` |

## Prioritized Human Review Focus

- **`run_once`** (`@domain(concurrent)`): multi-threaded parallel_for
- **`main`** (`@domain(concurrent)`): external I/O surface; multi-threaded parallel_for
