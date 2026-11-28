# Data

`scripts/run_all.py` writes all simulation data here. These folders are created when you run the code and are not tracked by git.

```
data/
├── raw/         time series of every run (.npz) + run metadata (.json)
└── processed/   aggregated metrics (.json) used to build the tables and figures
```

## `processed/`

| File | Written by | Content |
|---|---|---|
| `nominal_metrics.json` | `nominal` | Metrics per scenario × controller (global and per load event), energy balance, MPC design summary |
| `switched_metrics.json` | `switched` | Switched-PWM runs, including current-ripple windows |
| `timing.json` | `timing` | Controller computation time |
| `montecarlo_metrics.json` | `montecarlo` | Drawn plant/load factors and metrics of every Monte Carlo run |

## `raw/`

| Folder | Files | Sampling |
|---|---|---|
| `raw/nominal/` | `<scenario>_<controller>_nom_seed1.{npz,json}` | every 50 µs (transient), every 200 µs (urban) |
| `raw/switched/` | `transient_<controller>_sw_seed1.{npz,json}` | every 50 µs |
| `raw/mc_transient/`, `raw/mc_urban/` | `<scenario>_<controller>_mcNN.{npz,json}` | decimated ×20 (1 ms / 4 ms), float32 |

`<controller>` is `PI`, `RobustMPC` or `DOSMC`; `NN` is the Monte Carlo sample index 00–29.

### `.npz` columns

| Column | Unit | Meaning |
|---|---|---|
| `t` | s | time |
| `vdc` | V | DC-bus voltage |
| `iLb`, `iLsc` | A | battery / SC inductor current |
| `vb_t`, `vC_sc` | V | battery terminal voltage / SC capacitor voltage |
| `soc_b` | – | battery state of charge |
| `P_L`, `i_load` | W, A | load power / load current |
| `i_inj` | A | current injected into the bus by both converters |
| `u`, `u_un` | A | total HESS current command, after / before saturation |
| `Dhat`, `Dtrue` | V/s | NDO estimate / aggregated disturbance computed from the plant |
| `s` | V | sliding variable (DO–SMC) |
| `iLb_ref`, `iLsc_ref` | A | current references from the allocation |
| `db`, `dsc` | – | applied duty ratios |
| `umax`, `umin` | A | total-current limits |
| `qp_iter` | – | active-set iterations of the MPC QP (0 = unconstrained solution) |
| `rip_b_pp`, `rip_sc_pp` | A | peak-to-peak inductor-current ripple per switching period (switched model) |
| `e_meas` | V | measured voltage error |

### `.json` metadata

Each run records its identity (`run_id`, `timestamp_utc`, `controller`, `scenario`, `seed`), its settings (`switched`, `noise`, `overrides`, `Tend`, `log_every`), its outcome (`status`, `n_samples_logged`, `wall_time_s`, `final_state`), the full parameter vector `params`, the MPC design summary `mpc_design`, and `code_hash`, a SHA-256 prefix of `src/hess/*.py` that identifies the code version.
