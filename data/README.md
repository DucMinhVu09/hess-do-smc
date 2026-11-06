# Data

```
data/
├── processed/   in git: aggregated metrics that every results table is built from
└── raw/         not in git (~240 MB): time series of every simulation run
```

## `processed/` (in git)

| File | Content |
|---|---|
| `nominal_metrics.json` | Metrics per scenario × controller (global and per event), energy balance, MPC design summary |
| `montecarlo_metrics.json` | 30 samples × 3 controllers × 2 scenarios: drawn plant/load factors and metrics of each run |
| `sweeps_metrics.json` | Sweeps over λ, k<sub>s</sub>, c<sub>v</sub>, allocation variant and integration step |
| `switched_metrics.json` | Switched-PWM runs, including current-ripple windows |
| `timing.json` | Controller-update timing benchmark |

`python scripts/run_all.py report` rebuilds `results/tables/` and the Monte Carlo and sweep figures from these files alone.

## `raw/` (not in git)

There are two ways to get the raw time series.

1. **Regenerate them.** Runs are deterministic for a given seed.

   ```bash
   python scripts/run_all.py nominal      # data/raw/nominal/   (~30 s)
   python scripts/run_all.py switched     # data/raw/switched/  (~40 s)
   python scripts/run_all.py montecarlo   # data/raw/mc_*/      (~7.5 min on 2 cores)
   ```

2. **Download them.** Get the raw-data archive (`hess-dosmc-raw-data-v1.0.zip`) from the repository's **Releases** page and unpack it in the repository root:

   ```bash
   unzip hess-dosmc-raw-data-v1.0.zip     # creates data/raw/...
   ```

### Layout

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

Each run records the following fields:

- **Run identity:** `run_id`, `timestamp_utc`, `controller`, `scenario`, `scenario_source`, `seed`.
- **Simulation settings:** `switched`, `noise`, `overrides`, `Tend`, `log_every`.
- **Outcome:** `status`, `n_samples_logged`, `wall_time_s`, `final_state`.
- **Provenance:** `code_hash`, `python`, `machine`.
- **Configuration:** the full parameter vector `params` and the MPC design summary `mpc_design`.
- **Monte Carlo runs only:** `file` and `raw_decimation`.

### Provenance

- **Code hash of the stored runs:** `b9e050c0f2b2`. `code_hash` is the first 12 hex digits of a SHA-256 over `src/hess/*.py`.
- **Current hash:** `04fd635a0ffd`. The only later change to `src/hess` is a reworded module docstring in `kernel.py`, and the code itself is unchanged. Runs from this repository therefore give the same results but record the new hash.
