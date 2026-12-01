# Human Audit Card — Module `d5_audit`

- **Source:** `d5_audit.vs`
- **Functions:** `3` total (`1` pure, `2` effectful)
- **Contract Coverage (non-main):** `100.0%`
- **Unchecked Escape Blocks:** `0`
- **Working-Memory Mutable State Peak:** `5` (threshold `<= 7`, Crichton et al., 2021)

## Function Verification Surface

| Function | `@domain` | Declared Effects | Contracts (`req`/`ens`) | Mutable Vars | Cyclomatic | `unchecked` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `evaluate_tx` | `audit` | `[pure]` | `2/1` | `1` | `6` | `0` |
| `run_ledger` | `audit` | `[alloc, fs_read]` | `0/1` | `5` | `6` | `0` |
| `main` | `audit` | `[alloc, fs_read, io]` | `0/0` | `2` | `8` | `0` |

## Prioritized Human Review Focus

- **`run_ledger`** (`@domain(audit)`): external I/O surface
- **`main`** (`@domain(audit)`): external I/O surface
