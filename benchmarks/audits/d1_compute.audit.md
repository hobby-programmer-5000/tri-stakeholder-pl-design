# Human Audit Card — Module `d1_compute`

- **Source:** `d1_compute.vs`
- **Functions:** `4` total (`2` pure, `2` effectful)
- **Contract Coverage (non-main):** `100.0%`
- **Unchecked Escape Blocks:** `0`
- **Working-Memory Mutable State Peak:** `3` (threshold `<= 7`, Crichton et al., 2021)

## Function Verification Surface

| Function | `@domain` | Declared Effects | Contracts (`req`/`ens`) | Mutable Vars | Cyclomatic | `unchecked` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `init_grid` | `compute` | `[pure]` | `3/0` | `0` | `2` | `0` |
| `step_stencil` | `compute` | `[pure]` | `3/0` | `0` | `3` | `0` |
| `run_once` | `compute` | `[alloc]` | `0/1` | `3` | `3` | `0` |
| `main` | `compute` | `[alloc, io]` | `0/0` | `2` | `5` | `0` |

## Prioritized Human Review Focus

- **`main`** (`@domain(compute)`): external I/O surface
