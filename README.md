# DO–SMC for Battery–Supercapacitor Hybrid Energy Storage

Python simulation code for the paper **"Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty"** by V. T. Ha, V. D. Minh, N. V. Hai and N. M. Huy.

[![verify](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB)
![numba](https://img.shields.io/badge/accelerated%20with-numba-00A3E0)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**English** · [Tiếng Việt](README.vi.md)

<p align="center">
  <img src="assets/fig1_architecture.png" alt="HESS power stage and DO–SMC control architecture" width="100%">
  <br>
  <sub>DO–SMC control architecture for the battery–supercapacitor HESS (Fig. 1 of the paper).</sub>
</p>

## Overview

The system is the hybrid energy storage of an electric vehicle: a Li-ion battery and a supercapacitor connected to a 400 V DC bus through two bidirectional DC–DC converters, feeding the traction drive. A nonlinear disturbance observer (NDO) estimates the lumped load disturbance on the DC bus, and an integral sliding-mode controller uses that estimate to hold the bus voltage at its reference. The resulting current command is split between the two sources: the battery takes the slow part and the supercapacitor the fast transients, each within its own current limit.

The code simulates this controller (DO–SMC) together with a PI controller and a robust MPC on the same system. It includes:

- averaged and 20 kHz switched-PWM converter models, integrated with RK4 and compiled with numba;
- a transient test (acceleration and regenerative braking) and a 60 s urban driving cycle;
- performance metrics: DC-bus voltage deviation, settling time, battery peak current and slew rate, supercapacitor recovery time, current ripple, controller computation time and current-limit violations;
- Monte Carlo runs with parameter and load uncertainty;
- verification tests that run on every push.

## Getting started

```bash
git clone https://github.com/DucMinhVu09/hess-do-smc.git
cd hess-do-smc
pip install -r requirements.txt          # tested with Python 3.13

python scripts/run_all.py all            # all simulations, tables and figures (~10 min on 2 cores)
python tests/verify.py                   # verification tests
```

Each part of the pipeline can also be run on its own:

| Command | Runs |
|---|---|
| `python scripts/run_all.py nominal` | transient test and urban cycle, three controllers |
| `python scripts/run_all.py switched` | switched-PWM model (current ripple) |
| `python scripts/run_all.py timing` | controller computation time |
| `python scripts/run_all.py montecarlo --nproc 4` | Monte Carlo runs (180 simulations) |
| `python scripts/run_all.py report` | tables and figures from the stored runs |

Tables are written to `results/tables/` (Markdown and CSV), figures to `results/figures/` (PDF and PNG), and the run data to `data/` ([format](data/README.md)).

## Method

The outer loop is designed on the DC-bus voltage error e<sub>v</sub> = v<sub>dc</sub> − v<sub>dc</sub><sup>&#42;</sup>, with the total HESS current u as control input and a lumped disturbance D(t):

```math
\dot e_v = \frac{u}{C_{dc}} + D(t) \qquad (10)
```

**Disturbance observer** (13)–(14):

```math
\hat D = z + \lambda e_v, \qquad \dot z = -\lambda z - \lambda\left(\frac{u}{C_{dc}} + \lambda e_v\right)
```

**Sliding surface and control law** (18), (20):

```math
s = e_v + c_v \int_0^t e_v\, d\tau, \qquad
u = C_{dc}\left(-\hat D - c_v e_v - k_s\, \mathrm{sat}\!\left(\frac{s}{\phi_s}\right)\right)
```

**Current allocation** (23)–(27): a low-pass filter with time constant τ<sub>b</sub> gives the battery reference and the supercapacitor takes the remainder. Both references are limited to ±I<sub>b,max</sub> and ±I<sub>sc,max</sub>; when one source is at its limit, the remainder goes to the other. Each converter has an inner PI current loop with voltage feed-forward.

**Baselines.** The PI controller is tuned to the same closed-loop poles as DO–SMC, {−c<sub>v</sub>, −k<sub>s</sub>/φ<sub>s</sub>}. The robust MPC is offset-free (it uses the same disturbance estimate D̂), has a horizon of 20 steps with an LQR terminal cost, tightens its constraints for the estimation error, and solves its QP with a primal–dual active-set method.

All controllers run at 20 kHz with a one-sample computation delay and measurement noise.

## Simulation parameters

| Parameter | Value |
|---|---|
| DC-bus voltage reference v<sub>dc</sub><sup>&#42;</sup> / capacitance C<sub>dc</sub> | 400 V / 2.2 mF |
| Battery | 300 V, 40 Ah, R<sub>0</sub> = 80 mΩ |
| Supercapacitor | 120 F, 150–300 V, ESR = 10 mΩ |
| Current limits I<sub>b,max</sub> / I<sub>sc,max</sub> | 80 A / 180 A |
| Inductances L<sub>b</sub> / L<sub>sc</sub> | 1.5 mH / 1.0 mH |
| Observer gain λ | 250 s⁻¹ |
| Sliding surface c<sub>v</sub> / switching gain k<sub>s</sub> / boundary layer φ<sub>s</sub> | 100 s⁻¹ / 120 V/s / 0.5 V |
| Battery low-pass time constant τ<sub>b</sub> | 0.2 s |
| Inner current-loop bandwidth | 800 Hz |
| Sampling and PWM frequency | 20 kHz |

The full list, with units, is in [`configs/nominal.yaml`](configs/nominal.yaml).

## Repository structure

```
assets/                   architecture figure
configs/nominal.yaml      simulation parameters
src/hess/
  params.py               parameter vector shared by Python and numba
  kernel.py               plant (averaged + switched PWM), RK4, controllers, QP solver
  design.py               robust MPC design
  scenarios.py            load profiles (transient test, urban cycle)
  sim.py                  simulation runner, stores run data and metadata
  metrics.py              performance metrics
  timing.py               controller computation-time benchmark
  plots.py                figures (PDF + 300 dpi PNG)
scripts/run_all.py        simulation pipeline
tests/verify.py           verification tests
data/                     run data, created by the pipeline (format in data/README.md)
```

`tests/verify.py` checks observer convergence, energy balance of the averaged and switched models, PWM current ripple against its analytic value, the unconstrained MPC against the LQR, the metric functions, and that runs are deterministic.

## Citation

If you use this code, please cite the paper:

> V. T. Ha, V. D. Minh, N. V. Hai, N. M. Huy, "Robust Nonlinear Disturbance Observer–Based Sliding Mode Control for Constrained Hybrid Energy Storage Systems under Load Uncertainty," 2026.

## License

[MIT](LICENSE) © 2026 Vu Duc Minh
