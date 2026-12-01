# Human Audit Card — Module `d2_data`

- **Source:** `d2_data.vs`
- **Functions:** `6` total (`2` pure, `4` effectful)
- **Contract Coverage (non-main):** `100.0%`
- **Unchecked Escape Blocks:** `0`
- **Working-Memory Mutable State Peak:** `3` (threshold `<= 7`, Crichton et al., 2021)

## Function Verification Surface

| Function | `@domain` | Declared Effects | Contracts (`req`/`ens`) | Mutable Vars | Cyclomatic | `unchecked` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `lcg_step` | `data` | `[pure]` | `1/1` | `0` | `1` | `0` |
| `heap_push` | `data` | `[alloc]` | `2/0` | `1` | `3` | `0` |
| `heap_sift_down` | `data` | `[pure]` | `1/0` | `2` | `5` | `0` |
| `dijkstra_sum` | `data` | `[alloc]` | `1/1` | `2` | `9` | `0` |
| `run_once` | `data` | `[alloc]` | `0/1` | `3` | `6` | `0` |
| `main` | `data` | `[alloc, io]` | `0/0` | `2` | `5` | `0` |

## Prioritized Human Review Focus

- **`main`** (`@domain(data)`): external I/O surface
