# Human Audit Card — Module `d3_io`

- **Source:** `d3_io.vs`
- **Functions:** `3` total (`1` pure, `2` effectful)
- **Contract Coverage (non-main):** `50.0%`
- **Unchecked Escape Blocks:** `0`
- **Working-Memory Mutable State Peak:** `4` (threshold `<= 7`, Crichton et al., 2021)

## Function Verification Surface

| Function | `@domain` | Declared Effects | Contracts (`req`/`ens`) | Mutable Vars | Cyclomatic | `unchecked` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `combine_key` | `io` | `[pure]` | `0/0` | `0` | `1` | `0` |
| `process_logs` | `io` | `[alloc, fs_read]` | `0/1` | `4` | `7` | `0` |
| `main` | `io` | `[alloc, fs_read, io]` | `0/0` | `2` | `8` | `0` |

## Prioritized Human Review Focus

- **`process_logs`** (`@domain(io)`): external I/O surface
- **`main`** (`@domain(io)`): external I/O surface
