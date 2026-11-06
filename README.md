# DO–SMC for Battery–Supercapacitor Hybrid Energy Storage

**Python simulation and benchmark of nonlinear-disturbance-observer-based sliding-mode control (DO–SMC) for the DC bus of an electric-vehicle hybrid energy storage system (HESS), compared with PI and robust MPC.**

[![verify](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB)
![numba](https://img.shields.io/badge/accelerated%20with-numba-00A3E0)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**English** · [Tiếng Việt](README.vi.md)

This repository contains the simulation code for the paper *Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty* (V. T. Ha, V. D. Minh, N. V. Hai, N. M. Huy — University of Transport and Communications, Hanoi), prepared for GTSD 2026.

It simulates a 400 V DC bus fed by a Li-ion battery and a supercapacitor (SC) through two bidirectional boost converters, and compares three DC-bus voltage controllers on **the same plant, current allocation, current limits, load profiles and sensor noise**:

| Controller | Idea |
|---|---|
| **DO–SMC** | Nonlinear disturbance observer (NDO) + integral sliding-mode control, the method studied in the paper |
| **PI** | Tuned to the *same small-signal closed-loop poles* as DO–SMC, so the only difference is the observer |
| **Robust MPC** | Offset-free, constraint-tightened MPC that uses the *same* disturbance estimate as DO–SMC |

> [!NOTE]
> All numbers and plots here are produced by this code. They are not the tables or figures of the paper: the load profiles are reconstructed approximately from the paper's figures, and parameters the paper does not specify are assumed and documented (see [Parameters and assumptions](#parameters-and-assumptions)).

<p align="center">
  <img src="results/figures/fig03_vdc_transient.png" alt="DC-bus voltage of the three controllers during acceleration and regenerative braking" width="100%">
  <br>
  <sub><b>DC-bus voltage during a 60 kW acceleration (t ≈ 1.1 s) and −30 kW regenerative braking (t ≈ 4.05 s)</b>: nominal plant, sensor noise, seed 1. Right: zoomed views.</sub>
</p>

## Highlights

- **Fast compiled simulator.** The numba kernel runs the averaged model (RK4, 5 µs step) through a 6 s scenario in under 1 s. A switched 20 kHz PWM model (0.25 µs step) is used for current ripple.
- **Fair benchmark.** All three controllers share the plant, the battery/SC allocation, current limits, anti-windup, 50 µs sampling, a one-sample computation delay and the sensor noise.
- **Statistics, not single runs.** A paired Monte Carlo study (180 runs) covers ±10–50 % plant and load uncertainty and reports 95 % confidence intervals.
- **Sensitivity studies.** Sweeps cover the observer gain λ, switching gain k<sub>s</sub>, sliding-surface gain c<sub>v</sub>, allocation variant and integration step.
- **Verified.** 16 automated checks include an energy balance accurate to 10⁻¹⁴, PWM ripple vs. the analytic formula, unconstrained MPC ≡ LQR, the observer error bound and determinism.
- **Traceable.** Every table and figure is regenerated from stored run data by one command. Each raw run records its seed, full parameter vector and a code hash.

## Key results

**Transient test** (nominal plant, sensor noise, seed 1; full table in [`results/tables/table2_simulated_transient.md`](results/tables/table2_simulated_transient.md)):

| Metric | PI | Robust MPC | DO–SMC |
|---|---:|---:|---:|
| Max. DC-bus deviation (V) | 45.99 | **3.73** | 43.21 |
| Settling to ±2 V after acceleration (s) | 0.189 | **0.161** | 0.179 |
| RMS voltage error (V) | 6.609 | **0.575** | 6.258 |
| Battery-current peak (A) | 80.4 | 80.4 | 80.4 |
| Battery ripple, peak-to-peak, PWM model (A) | 2.62 | 2.62 | 2.62 |
| Controller update time, median (µs) | 0.196 | 0.696 | **0.175** |

**Urban driving cycle, Monte Carlo** (30 paired samples; max. deviation, mean ± std): PI 13.189 ± 0.772 V · Robust MPC 0.553 ± 0.035 V · DO–SMC 11.459 ± 0.704 V.

**What the simulations show**

1. **The observer helps, modestly.** PI and DO–SMC have identical small-signal poles, so the difference comes from the NDO. It lowers the max. deviation by 2.59 V on the transient test (paired 95 % CI [−2.82, −2.35] V) and by 1.73 V on the urban cycle ([−1.76, −1.70] V).
2. **With the nominal gains, the switching term is the bottleneck.** k<sub>s</sub> = 120 V/s caps the sliding-mode correction at C<sub>dc</sub>·k<sub>s</sub> ≈ 0.26 A. Meanwhile the observer error peaks at |D̃|<sub>max</sub> ≈ 4.6–5.1 kV/s at load steps, so the reaching condition k<sub>s</sub> > |D̃|<sub>max</sub> (Eq. 38 of the paper) is not met. Outside its boundary layer DO–SMC then relies on D̂ and c<sub>v</sub>·e only. The robust MPC has the same estimate and poles but uncapped linear feedback, which is why it is an order of magnitude tighter (3.73 V vs 43.21 V).
3. **Meeting the reaching condition closes the gap.** Raising k<sub>s</sub> to 5000 V/s satisfies Eq. 38 (φ<sub>s</sub> is scaled to keep k<sub>s</sub>/φ<sub>s</sub> = 240 s⁻¹). The max. deviation then drops from 43.16 V to 3.45 V. That is on par with the robust MPC (3.62 V in the same noise-free setting) at about a quarter of its update time. This is a single noise-free run on the transient test ([`table6`](results/tables/table6_sweep_ks.md)).
4. **Battery stress is set by the allocation, not the voltage controller.** Battery peak, ripple, RMS current, SOC and Ah throughput are the same for all three controllers (to within 0.01 %). They follow from I<sub>b,max</sub> = 80 A, the low-pass time constant τ<sub>b</sub> and the converter L–f<sub>sw</sub>.
5. **The MPC constraints never became active in the nominal runs**, so the MPC behaved as "NDO + LQR". With active constraints its update takes 5.58 µs, against 0.175 µs for DO–SMC.

The full write-up, with all tables, Monte Carlo outliers and sweep discussion, is in [`docs/REPORT.md`](docs/REPORT.md).

## Figures

<table>
<tr>
<td width="50%"><img src="results/figures/fig02_load_transient.png" alt="Transient load profile"><br><sub>Transient load: 0 → 60 kW (acceleration), −30 kW (regeneration), 8 kW.</sub></td>
<td width="50%"><img src="results/figures/fig06_disturbance_estimate.png" alt="Disturbance and NDO estimate"><br><sub>Aggregated disturbance D and NDO estimate D̂ (DO–SMC run). The error D̃ spikes at load steps.</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig04_ib_transient.png" alt="Battery current"><br><sub>Battery current reaches the 80 A limit identically for all three controllers.</sub></td>
<td><img src="results/figures/fig05_isc_transient.png" alt="Supercapacitor current"><br><sub>The supercapacitor supplies the rest of the transient power.</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig12_sweep_ks_condition.png" alt="Switching gain versus observer error"><br><sub>k<sub>s</sub> sweep: the reaching condition k<sub>s</sub> > |D̃|<sub>max</sub> holds only at 5000 V/s.</sub></td>
<td><img src="results/figures/fig13_sweep_ks_maxdev.png" alt="Max deviation versus switching gain"><br><sub>Max. DC-bus deviation vs. k<sub>s</sub> (φ<sub>s</sub> = k<sub>s</sub>/240).</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig10_mc_maxdev_transient.png" alt="Monte Carlo transient"><br><sub>Monte Carlo, transient test (30 paired samples). Two power-limited samples show 57–110 V for all controllers.</sub></td>
<td><img src="results/figures/fig10_mc_maxdev_urban.png" alt="Monte Carlo urban"><br><sub>Monte Carlo, urban cycle (30 paired samples).</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig07_load_urban.png" alt="Urban cycle load"><br><sub>60 s urban driving-cycle load.</sub></td>
<td><img src="results/figures/fig08_soc_urban.png" alt="Battery and SC state of charge"><br><sub>Battery and SC state of charge over the urban cycle.</sub></td>
</tr>
<tr>
<td><img src="results/figures/fig11_sweep_lambda.png" alt="Observer gain sweep"><br><sub>Observer gain sweep: max. deviation falls from 174 V (λ = 50) to 10.6 V (λ = 1000).</sub></td>
<td><img src="results/figures/fig09_vdc_urban.png" alt="DC-bus voltage, urban cycle"><br><sub>DC-bus voltage over the urban cycle, with zoomed views.</sub></td>
</tr>
</table>

Every figure is also saved as a vector PDF in [`results/figures/`](results/figures).

## Model and controllers

```mermaid
flowchart TB
    subgraph CTRL["Digital controller: Ts = 50 µs, one-sample delay"]
        OUTER["Outer DC-bus voltage loop<br/>PI · DO–SMC + NDO · Robust MPC + NDO"]
        ALLOC["Battery / SC current allocation<br/>low-pass τ_b to battery, remainder to SC<br/>current limits + shortfall redistribution"]
        IB["Battery current loop<br/>PI + voltage feed-forward"]
        IS["SC current loop<br/>PI + voltage feed-forward"]
    end
    subgraph PLANT["HESS plant: averaged model or 20 kHz switched PWM"]
        BB["Li-ion battery<br/>+ bidirectional boost leg"]
        SB["Supercapacitor<br/>+ bidirectional boost leg"]
        BUS["DC bus C_dc<br/>reference 400 V"]
        LOAD["Traction load P_L(t)<br/>constant power"]
    end
    OUTER -->|"total current command u"| ALLOC
    ALLOC -->|"i_b reference"| IB
    ALLOC -->|"i_sc reference"| IS
    IB -->|"duty d_b"| BB
    IS -->|"duty d_sc"| SB
    BB --> BUS
    SB --> BUS
    LOAD --> BUS
    BUS -.->|"measured v_dc, i_b, i_sc, v_b, v_sc + noise"| OUTER
```

**Plant.** Two averaged bidirectional boost legs feed the DC bus, which supplies a constant-power traction load. In the switched model, the duty ratios d are replaced by switch states from a 20 kHz triangular carrier.

```math
\begin{aligned}
L_b\,\dot i_b &= v_b - r_b\, i_b - (1-d_b)\,v_{dc}, &\qquad v_b &= \mathrm{OCV}(\mathrm{SOC}) - R_0\, i_b \\
L_{sc}\,\dot i_{sc} &= v_{sc} - r_{sc}\, i_{sc} - (1-d_{sc})\,v_{dc}, &\qquad v_{sc} &= v_C - R_{esr}\, i_{sc} \\
C_{dc}\,\dot v_{dc} &= (1-d_b)\, i_b + (1-d_{sc})\, i_{sc} - P_L(t)/v_{dc} & & \\
C_{sc}\,\dot v_C &= -i_{sc}, &\qquad \dot{\mathrm{SOC}} &= -\eta_b\, i_b/(3600\,Q_b)
\end{aligned}
```

**Outer-loop design model.** The control input u is the total HESS current injected into the bus (Eq. 10 of the paper with f = 0, g = 1/C<sub>dc</sub>). D lumps the unmeasured load current, inner-loop tracking error and parameter mismatch, in V/s:

```math
\dot e_v = \frac{u}{C_{dc}} + D(t), \qquad e_v = v_{dc} - v_{dc}^{*}
```

**DO–SMC** combines the nonlinear disturbance observer (Eqs. 13–14) with an integral sliding surface and control law (Eqs. 18, 20):

```math
\hat D = z + \lambda e_v, \qquad \dot z = -\lambda z - \lambda\left(\frac{u}{C_{dc}} + \lambda e_v\right)
```

```math
s = e_v + c_v \int_0^t e_v\, d\tau, \qquad
u = C_{dc}\left(-\hat D - c_v e_v - k_s\, \mathrm{sat}\!\left(\frac{s}{\phi_s}\right)\right)
```

so that

```math
\dot s = -k_s\,\mathrm{sat}(s/\phi_s) + \tilde D, \qquad \dot{\tilde D} = \dot D - \lambda \tilde D, \qquad \tilde D = D - \hat D .
```

**Baselines**

- **PI:** u = −C<sub>dc</sub>(k<sub>p</sub> e<sub>v</sub> + k<sub>i</sub> ∫e<sub>v</sub>), with k<sub>p</sub> = c<sub>v</sub> + k<sub>s</sub>/φ<sub>s</sub> and k<sub>i</sub> = c<sub>v</sub> k<sub>s</sub>/φ<sub>s</sub>. Its closed-loop poles are {−c<sub>v</sub>, −k<sub>s</sub>/φ<sub>s</sub>} = {−100, −240} s⁻¹, the same as DO–SMC inside its boundary layer.
- **Robust MPC:** discrete model e<sub>k+1</sub> = e<sub>k</sub> + T<sub>s</sub>δ<sub>k</sub>, ξ<sub>k+1</sub> = ξ<sub>k</sub> + T<sub>s</sub>e<sub>k</sub> with δ = u/C<sub>dc</sub> + D̂. D̂ is held over the horizon, which makes the MPC offset-free.
  - Horizon N = 20. The weights are fitted so that the unconstrained MPC equals the LQR with poles {−100, −240} s⁻¹; the terminal cost comes from the DARE.
  - Constraints are tightened stage by stage for |D̃| ≤ 2000 V/s (Chisci et al., 2001).
  - The box QP is solved by a primal–dual active-set method (Hintermüller et al., 2002).

**Shared by all three controllers:** conditional-integration anti-windup and a total-current limit computed from the measured source voltages.

**Battery/SC allocation** (Eqs. 23–27, power form). A low-pass filter assigns the slow part of P<sup>&#42;</sup> = v<sub>dc</sub>·u to the battery and the rest to the SC. If one source saturates, the shortfall is passed to the other:

```math
\tau_b \dot P_{lp} + P_{lp} = P^{*},\qquad
P_{sc} = \mathrm{sat}_{sc}\!\left(P^{*} - \mathrm{sat}_{b}(P_{lp})\right),\qquad
P_{b} = \mathrm{sat}_{b}\!\left(P^{*} - P_{sc}\right)
```

The battery limit is ±v<sub>b</sub>I<sub>b,max</sub>. The SC limit is ±v<sub>sc</sub>I<sub>sc,max</sub> inside its 150–300 V window. Without the redistribution step (`alloc_mode: 0`, i.e. i<sub>sc</sub><sup>&#42;</sup> = i<sub>HESS</sub><sup>&#42;</sup> − i<sub>b</sub><sup>&#42;</sup> computed from the unsaturated battery reference), the bus collapses at ≈1.39 s in the transient test for all three controllers ([`table8`](results/tables/table8_allocation_ablation.md)).

**Inner loops.** Current PI loops with voltage feed-forward, 800 Hz bandwidth and duty limits [0, 0.95].

**Numerics.** Fixed-step RK4 at 5 µs (averaged model) or 0.25 µs (switched model). Changing the step from 5 µs to 1.25 µs changes the results by less than 0.1 % ([`table9`](results/tables/table9_timestep_convergence.md)).

**Scenarios**

- **Transient (6 s):** 0 → 60 kW at ≈1.1 s, −30 kW at ≈4.05 s, 8 kW at ≈5.45 s, with a ±3 % ripple at 1.1 Hz.
- **Urban (60 s):** twelve steps between −32 and +52 kW.
- Both load profiles are reconstructed approximately from the paper's figures ([`scenarios.py`](src/hess/scenarios.py)).

**Monte Carlo.** 30 samples × 3 controllers × 2 scenarios = 180 runs. Each sample is shared by all three controllers (paired design). The *true* plant is perturbed uniformly: C<sub>dc</sub> ±20 %, L ±10 %, r ±50 %, R<sub>0</sub> ±30 %, ESR ±30 %, load ±10 %. All three controllers also see the same noise sequence and keep their nominal design values.

## Reproduce

```bash
git clone https://github.com/DucMinhVu09/hess-do-smc.git
cd hess-do-smc
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python tests/verify.py                 # 16 checks -> results/verification.json (first run compiles numba)
python scripts/run_all.py nominal      # nominal transient + urban runs -> data/raw/nominal (~30 s)
python scripts/run_all.py report       # all tables + figures from stored data (seconds)
python scripts/run_all.py all          # everything from scratch (~10 min on 2 cores)
```

| Stage | What it does | Output |
|---|---|---|
| `nominal` | 6 s transient + 60 s urban runs, 3 controllers, seed 1 | `data/raw/nominal/`, `data/processed/nominal_metrics.json` |
| `sweeps` | λ, k<sub>s</sub>, c<sub>v</sub>, allocation variant, step size (noise-free) | `data/processed/sweeps_metrics.json` |
| `switched` | 20 kHz PWM model on the transient test (current ripple) | `data/raw/switched/`, `data/processed/switched_metrics.json` |
| `timing` | Cost of one controller update (compiled loop) | `data/processed/timing.json` |
| `montecarlo` | 180 paired runs, `--nproc` worker processes | `data/raw/mc_*/`, `data/processed/montecarlo_metrics.json` |
| `report` | Tables and figures only (no simulation) | `results/tables/`, `results/figures/` |

The full pipeline took 564 s on a 2-core 2.1 GHz Xeon, of which 443 s was Monte Carlo.

Raw time series (~240 MB) are not stored in git. `report` rebuilds every table and the Monte Carlo/sweep figures from `data/processed/`. The time-series figures need `data/raw/nominal/`: run `nominal` (about 30 s) or unpack the raw-data archive from the Releases page ([`data/README.md`](data/README.md)).

## Repository layout

```
configs/nominal.yaml      every parameter with unit and source tag (PAPER-T1 / ASSUMED)
src/hess/
  params.py               flat parameter vector shared by Python and numba
  kernel.py               plant (averaged + switched PWM), RK4, digital controllers, box-QP solver
  design.py               robust-MPC design: weights, condensed matrices, constraint tightening
  scenarios.py            load profiles (transient, urban)
  sim.py                  run wrapper: calls the kernel, stores raw data + metadata
  metrics.py              performance indices (definitions, units, windows)
  timing.py               controller-update benchmark
  plots.py                IEEE-style figures (vector PDF + 300 dpi PNG)
scripts/run_all.py        command-line pipeline (nominal | sweeps | switched | timing | montecarlo | report | all)
tests/verify.py           16 physics / numerics / reproducibility checks
data/processed/           aggregated metrics (JSON) that all tables are built from
data/raw/                 raw time series (git-ignored; see data/README.md)
results/tables/           Tables 2–9 (Markdown + CSV)
results/figures/          Figures 2–13 (PDF + PNG)
docs/REPORT.md            full simulation report (Vietnamese: docs/REPORT.vi.md)
```

## Parameters and assumptions

Values from Table 1 of the paper are tagged `PAPER-T1` in [`configs/nominal.yaml`](configs/nominal.yaml). Everything else is tagged `ASSUMED`.

| Parameter | Value | Source |
|---|---|---|
| DC-bus reference / capacitance | 400 V / 2.2 mF | Table 1 |
| Battery nominal voltage / capacity | 300 V / 40 Ah | Table 1 |
| SC capacitance / voltage window | 120 F / 150–300 V | Table 1 |
| Current limits I<sub>b,max</sub> / I<sub>sc,max</sub> | 80 A / 180 A | Table 1 |
| Inductances L<sub>b</sub> / L<sub>sc</sub> | 1.5 mH / 1.0 mH | Table 1 |
| Observer gain λ | 250 s⁻¹ | Table 1 |
| Switching gain k<sub>s</sub> / boundary layer φ<sub>s</sub> | 120 V/s / 0.5 V | Table 1 |
| Sliding-surface gain c<sub>v</sub> | 100 s⁻¹ | assumed (swept 50–400) |
| Battery low-pass time constant τ<sub>b</sub> | 0.2 s | assumed |
| Leg resistances r<sub>b</sub> / r<sub>sc</sub> | 30 mΩ / 20 mΩ | assumed |
| Battery R<sub>0</sub> / SC ESR | 80 mΩ / 10 mΩ | assumed |
| OCV(SOC) | 300 V + 25 V·(SOC − 0.7) | assumed |
| Initial SOC / SC voltage | 0.7 / 250 V | assumed |
| Inner current-loop bandwidth / duty limit | 800 Hz / [0, 0.95] | assumed |
| Sampling = PWM frequency, computation delay | 20 kHz, 1 sample | assumed |
| Sensor noise σ<sub>v</sub> / σ<sub>i</sub> | 0.2 V / 0.2 A | assumed |
| MPC horizon / assumed bound on \|D̃\| | 20 / 2000 V/s | assumed |

## Verification

`python tests/verify.py` runs 16 checks and writes [`results/verification.json`](results/verification.json). All 16 pass.

| Check | Result |
|---|---|
| NDO (Eqs. 13–14) alone, constant disturbance | error → 1.2·10⁻⁸ (converges to 0) |
| NDO alone, ramp disturbance ρ | steady-state error 200.0 = ρ/λ |
| Energy balance, averaged / switched model | relative residual 1.1·10⁻¹⁴ / 6.0·10⁻¹⁴ |
| PWM ripple vs. analytic v·d·T<sub>s</sub>/L | battery 2.500 vs 2.499 A · SC 4.750 vs 4.688 A |
| Averaged vs. switched model, max. deviation | 43.21 vs 43.22 V |
| Integration step 5 µs vs 1.25 µs | < 0.1 % change |
| Unconstrained MPC ≡ LQR | relative deviation 7·10⁻¹⁴; poles −240, −100 s⁻¹ |
| Observer bound (Eq. 17) in closed loop | \|D̃\|<sub>max</sub> = 4.62 kV/s ≤ ρ/λ = 10.7 kV/s |
| Determinism and controller reset | identical traces for the same seed |
| Metric functions on hand-computable signals | settling, recovery and slew match analytic values |
| Idle steady state, parameter-index table | \|e\| < 0.002 V · consistent |
| *Info:* Eq. 38 with k<sub>s</sub> = 120 V/s | not satisfied (\|D̃\|<sub>max</sub> = 4.62 kV/s) |

## Limitations

- **Offline simulation only:** no hardware-in-the-loop, dead-time, switching losses, thermal or ageing models.
- **Approximate load profiles**, reconstructed by eye from the paper's figures. Replace them with measured drive-cycle data before making quantitative claims.
- **Assumed parameters affect the conclusions.** The influence of c<sub>v</sub>, λ and k<sub>s</sub> is quantified by the sweeps.
- **The robust MPC is one reasonable design** (offset-free, restricted constraints); other MPC formulations may perform differently.
- **Timings are relative.** They come from compiled code on a server CPU, not from an embedded controller.

## Citation

If this code is useful to you, please cite it with GitHub's **Cite this repository** button (generated from [`CITATION.cff`](CITATION.cff)).

Related paper: V. T. Ha, V. D. Minh, N. V. Hai, N. M. Huy, “Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty,” prepared for the 8th International Conference on Green Technology and Sustainable Development (GTSD 2026).

Methods used in the baselines:

- L. Chisci, J. A. Rossiter, G. Zappa, “Systems with persistent disturbances: predictive control with restricted constraints,” *Automatica*, 37(7), 1019–1028, 2001.
- M. Hintermüller, K. Ito, K. Kunisch, “The primal-dual active set strategy as a semismooth Newton method,” *SIAM J. Optim.*, 13(3), 865–888, 2002.

## License

[MIT](LICENSE) © 2026 Vu Duc Minh
