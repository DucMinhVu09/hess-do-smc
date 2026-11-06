# Simulation report: HESS DO–SMC benchmark

**English** · [Tiếng Việt](REPORT.vi.md) · [Back to README](../README.md)

- **Run date:** 2026-11-06.
- **Environment:** Python 3.13, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, numba 0.68.1; Intel Xeon 2.1 GHz, 2 cores.
- **Runtime:** `python scripts/run_all.py all` completed in 564 s.
- **Checks:** `python tests/verify.py` passes **16/16**.

Every number below comes from `results/tables/*.md`. `scripts/run_all.py report` builds those tables from `data/processed/*.json`, which is computed from the raw runs in `data/raw/`.

## Contents

1. [What was run](#1-what-was-run)
2. [Transient test](#2-transient-test-nominal)
3. [Urban driving cycle](#3-urban-driving-cycle-nominal)
4. [Monte Carlo](#4-paired-monte-carlo)
5. [Parameter sweeps](#5-parameter-sweeps-transient-test-noise-free)
6. [Allocation variant](#6-allocation-variant)
7. [Switched PWM model and current ripple](#7-switched-pwm-model-and-current-ripple)
8. [Computation time](#8-computation-time)
9. [Integration-step convergence](#9-integration-step-convergence)
10. [Verification](#10-verification)
11. [Assumptions and limitations](#11-assumptions-and-limitations)

## 1. What was run

| Group | Content | Output |
|---|---|---|
| Nominal | 6 s transient test (acceleration / regenerative braking) and 60 s urban cycle; 3 controllers; sensor noise; seed 1 | `table2_simulated_transient`, `table3_simulated_urban`, Figs. 2–9 |
| Paired Monte Carlo | 30 samples × 3 controllers × 2 scenarios = 180 runs. All three controllers share each sample: the same true-plant deviation (C<sub>dc</sub> ±20 %, L ±10 %, r ±50 %, R<sub>0</sub> ±30 %, ESR ±30 %, load ±10 %) and the same noise sequence | `table4_montecarlo_*`, Fig. 10 |
| Parameter sweeps | λ; k<sub>s</sub> (with k<sub>s</sub>/φ<sub>s</sub> = 240 s⁻¹ kept constant); c<sub>v</sub>; allocation variant; integration step | `table5`–`table9`, Figs. 11–13 |
| Switched PWM model | Transient test, 20 kHz carrier, 0.25 µs step, used for current ripple | `data/processed/switched_metrics.json` |
| Timing | Cost of one controller update (numba-compiled loop) | `data/processed/timing.json` |

**Metric definitions** ([`src/hess/metrics.py`](../src/hess/metrics.py)):

- All metrics use the true plant signals, not the noisy measurements.
- "Global" metrics use t ≥ 0.5 s.
- Event windows start just before a load step and end 0.1 s before the next one.
- **Settling time:** the first time after which |e| stays within ±2 V until the window ends.
- **SC recovery:** the time from the |i<sub>sc</sub>| peak until |i<sub>sc</sub>| stays below 10 % of that peak.

## 2. Transient test (nominal)

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation, t>=0.5 s (V) | 45.99 | 3.73 | 43.21 |
| Max. voltage deviation, accel. event (V) | 40.93 | 2.92 | 37.65 |
| Max. voltage deviation, regen. event (V) | 45.99 | 3.73 | 43.21 |
| Settling time ±2 V, accel. (s) | 0.189 | 0.161 | 0.179 |
| Settling time ±2 V, regen. (s) | 0.214 | 0.179 | 0.203 |
| RMS voltage error, t>=0.5 s (V) | 6.609 | 0.575 | 6.258 |
| Battery-current peak \|i_b\| (A) | 80.4 | 80.4 | 80.4 |
| Max battery slew, 1 ms avg (A/s) | 2386 | 2202 | 2433 |
| SC current recovery to 10 % peak, accel. (s) | n/a | n/a | n/a |
| SC current recovery to 10 % peak, regen. (s) | 1.152 | 1.151 | 1.152 |
| Battery ripple p-p, switched model, 2-3.5 s (A) | 2.62 | 2.62 | 2.62 |
| SC ripple p-p, switched model, 2-3.5 s (A) | 4.76 | 4.76 | 4.76 |
| Controller update time, median (us) | 0.196 | 0.696 | 0.175 |
| Current-limit violation (>1 % over limit) | No | No | No |
| Max \|i_b\| above limit (A) | 0.41 | 0.41 | 0.41 |
| Max NDO error \|D~\| (V/s) | – | 5653 | 5070 |
| Status | ok | ok | ok |

**Observations**

1. **DO–SMC vs. PI.** DO–SMC is slightly better than PI: −2.78 V in this run and −2.59 V on average over the Monte Carlo study (Section 4). PI is tuned to DO–SMC's small-signal poles {−c<sub>v</sub>, −k<sub>s</sub>/φ<sub>s</sub>} = {−100, −240} s⁻¹, so the improvement comes from the observer.
2. **The robust MPC is an order of magnitude tighter** (3.73 V vs 43.21 V), even though it uses the same estimate D̂ and the same small-signal poles. The difference is the switching term:
   - With k<sub>s</sub> = 120 V/s, the largest sliding-mode correction is C<sub>dc</sub>·k<sub>s</sub> ≈ 0.26 A.
   - Outside the boundary layer (|s| > φ<sub>s</sub>), DO–SMC therefore acts as D̂ compensation plus c<sub>v</sub>·e only.
   - At load steps the observer error reaches |D̃|<sub>max</sub> ≈ 5.1 kV/s (row "Max NDO error"), far above k<sub>s</sub>. The reaching condition k<sub>s</sub> > |D̃|<sub>max</sub> (Eq. 38) is not met (Section 5).
3. **Sliding-surface wind-up after a large step.**
   - During the 60 kW acceleration dip, the integral surface s = e + c<sub>v</sub>∫e winds up to s ≈ −258 V at t ≈ 1.16 s.
   - With s far outside the boundary layer, the control law gives ė = −c<sub>v</sub>e + k<sub>s</sub> + D̃. The error therefore sits near e ≈ k<sub>s</sub>/c<sub>v</sub> = 1.2 V while s unwinds at ≈ k<sub>s</sub> = 120 V/s.
   - s re-enters the boundary layer at t ≈ 3.23 s. The mean error is 0.9–1.6 V over 1.5–3.2 s, peaking at 1.94 V, just inside the ±2 V band. PI has no such plateau: its mean error over 1.5–3.0 s is −0.10 V.
   - This plateau explains the slow-settling DO–SMC outliers in Section 4 and the c<sub>v</sub> = 50 s⁻¹ case in Section 5.
4. **Battery stress does not depend on the voltage controller.** Battery peak (80.4 A), ripple and SC recovery are the same for all three controllers, and the max. battery slew rate differs by less than 10 % (2202–2433 A/s). They are set by I<sub>b,max</sub>, the battery low-pass filter τ<sub>b</sub> and the converter L–f<sub>sw</sub>.
5. **SC recovery after acceleration is "n/a" for all three.** The battery stays saturated at 80 A for the whole 60 kW phase, so the SC must carry the remainder continuously. This is a physical consequence of the current limit. After regenerative braking, recovery takes ≈1.15 s for all three controllers.
6. **No current-limit violations.** The 0.41 A overshoot above 80 A is the inner-loop transient and stays below the 1 % tolerance.

## 3. Urban driving cycle (nominal)

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation (V) | 13.39 | 0.54 | 11.60 |
| RMS voltage error (V) | 1.551 | 0.071 | 1.335 |
| Battery-current peak (A) | 80.5 | 80.5 | 80.5 |
| Battery RMS current (A) | 66.62 | 66.62 | 66.62 |
| Battery Ah throughput (Ah) | 0.9841 | 0.9840 | 0.9841 |
| Final battery SOC (%) | 68.835 | 68.835 | 68.835 |
| Min SC voltage (V) | 237.7 | 237.7 | 237.7 |
| Current-limit violation | No | No | No |

The ranking matches the transient test: robust MPC 0.54 V, DO–SMC 11.60 V, PI 13.39 V. Battery quantities (peak, RMS, Ah throughput, final SOC) and the minimum SC voltage agree to within 0.01 % across the controllers.

## 4. Paired Monte Carlo

**Transient test**

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation (V) mean ± std [min, max] | 47.735 ± 12.243 [41.972, 110.446] | 8.972 ± 21.517 [3.350, 110.557] | 45.147 ± 12.792 [39.317, 110.518] |
| RMS voltage error (V) mean ± std [min, max] | 7.149 ± 3.025 [5.970, 22.557] | 1.483 ± 3.941 [0.516, 21.194] | 6.799 ± 3.010 [5.643, 22.142] |
| Battery-current peak (A) mean ± std [min, max] | 80.550 ± 0.787 [80.338, 84.714] | 80.553 ± 0.805 [80.337, 84.811] | 80.549 ± 0.787 [80.337, 84.713] |
| Settling ±2 V accel. (s) mean ± std [min, max] | 0.189 ± 0.001 [0.186, 0.191] (NaN=2) | 0.161 ± 0.003 [0.154, 0.166] (NaN=2) | 0.365 ± 0.566 [0.178, 2.240] (NaN=2) |
| Failed runs / total | 0/30 | 0/30 | 0/30 |
| Runs with current-limit violation | 1 | 1 | 1 |
| Paired Δ max dev (DO-SMC − PI) mean [95 % CI] (V) |  |  | -2.588 [-2.822, -2.353] |
| Paired Δ max dev (DO-SMC − Robust MPC) mean [95 % CI] (V) |  |  | 36.175 [32.445, 39.905] |

**Urban cycle**

| Performance index | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| Max. voltage deviation (V) mean ± std [min, max] | 13.189 ± 0.772 [12.010, 14.614] | 0.553 ± 0.035 [0.489, 0.609] | 11.459 ± 0.704 [10.369, 12.763] |
| RMS voltage error (V) mean ± std [min, max] | 1.531 ± 0.088 [1.399, 1.690] | 0.071 ± 0.004 [0.064, 0.079] | 1.316 ± 0.084 [1.189, 1.468] |
| Battery-current peak (A) mean ± std [min, max] | 80.423 ± 0.030 [80.366, 80.486] | 80.423 ± 0.030 [80.366, 80.486] | 80.423 ± 0.030 [80.366, 80.486] |
| Failed runs / total | 0/30 | 0/30 | 0/30 |
| Runs with current-limit violation | 0 | 0 | 0 |
| Paired Δ max dev (DO-SMC − PI) mean [95 % CI] (V) |  |  | -1.730 [-1.758, -1.702] |
| Paired Δ max dev (DO-SMC − Robust MPC) mean [95 % CI] (V) |  |  | 10.906 [10.654, 11.158] |

**Observations**

1. **DO–SMC vs. PI.** The paired difference is small but statistically clear: −2.588 V (95 % CI [−2.822, −2.353]) on the transient test and −1.730 V ([−1.758, −1.702]) on the urban cycle.
2. **DO–SMC vs. robust MPC.** The paired difference is +36.2 V (transient) and +10.9 V (urban) in favour of the MPC.
3. **Two power-limited samples (1 and 25) affect all three controllers equally.**
   - Their load scale factor (≈1.088) pushes the peak load to ≈67 kW, close to the ≈69 kW that the HESS can deliver within its current limits.
   - The total-current command is saturated 8–16 % of the time, and the max. deviation reaches 57–110 V for every controller.
   - The NaN settling times and the single limit-violation run (sample 25, battery peak 84.7 A) come from these samples.
   - This is a power limit of the system, not of a controller. Both samples are kept in the statistics.
4. **Slow-settling DO–SMC samples.** In 3 of the 30 samples (0, 3 and 21), DO–SMC needs 1.30–2.24 s to settle after acceleration, while PI and MPC settle within 0.2 s in every sample that is not power-limited. In these samples the wind-up plateau of Section 2 (e ≈ k<sub>s</sub>/c<sub>v</sub> plus the 1.1 Hz load ripple) touches the ±2 V band edge, so the settling time is only reached when s re-enters the boundary layer.

## 5. Parameter sweeps (transient test, noise-free)

**Observer gain λ**

| DO-SMC, λ sweep | max \|e\| (V) | RMS e (V) | max \|D~\| (V/s) |
|---|---|---|---|
| λ = 50 | 173.72 | 54.137 | 34964 |
| λ = 100 | 108.77 | 16.735 | 13726 |
| λ = 250 | 43.16 | 6.258 | 4621 |
| λ = 500 | 21.91 | 3.046 | 2415 |
| λ = 1000 | 10.61 | 1.452 | 1995 |

**Switching gain k<sub>s</sub>** (with φ<sub>s</sub> = k<sub>s</sub>/240, so the small-signal slope inside the boundary layer is unchanged)

| DO-SMC, ks sweep | max \|e\| (V) | RMS e (V) | max \|D~\| (V/s) | Eq.(38) ks>\|D~\|max |
|---|---|---|---|---|
| ks = 120, φ = 0.500 | 43.16 | 6.258 | 4621 | no |
| ks = 500, φ = 2.083 | 39.73 | 5.707 | 4658 | no |
| ks = 1000, φ = 4.167 | 35.22 | 5.021 | 4708 | no |
| ks = 2000, φ = 8.333 | 26.22 | 3.555 | 4814 | no |
| ks = 5000, φ = 20.833 | 3.45 | 0.541 | 4955 | yes |

**Sliding-surface gain c<sub>v</sub>** (PI gains follow c<sub>v</sub> so both keep the same poles)

| cv (1/s) | PI max\|e\| (V) | DO-SMC max\|e\| (V) | PI settle accel (s) | DO-SMC settle accel (s) |
|---|---|---|---|---|
| cv = 50 | 91.38 | 81.86 | 0.207 | 2.260 |
| cv = 100 | 45.94 | 43.16 | 0.189 | 0.180 |
| cv = 200 | 24.49 | 23.00 | 0.175 | 0.169 |
| cv = 400 | 12.64 | 11.86 | 0.160 | 0.156 |

**Observations**

1. **λ.** A larger observer gain shrinks |D̃|<sub>max</sub>, which Eq. 17 bounds by ρ<sub>D</sub>/λ: from 35.0 kV/s at λ = 50 to 2.0 kV/s at λ = 1000. For λ ≥ 250 the deviation falls roughly in proportion to 1/λ: 43.16 V at λ = 250, 21.91 V at 500 and 10.61 V at 1000.
2. **k<sub>s</sub>.** The reaching condition k<sub>s</sub> > |D̃|<sub>max</sub> holds only at k<sub>s</sub> = 5000 V/s. There the deviation falls to 3.45 V, on par with the robust MPC (3.62 V in the same noise-free setting, `table8`). When Eq. 38 holds, DO–SMC performs as the analysis predicts; with the nominal k<sub>s</sub> = 120 V/s it does not hold in this simulation. The k<sub>s</sub> = 5000 V/s case is a single noise-free run on the transient test and has not been through the Monte Carlo study.
3. **c<sub>v</sub>.** With c<sub>v</sub> = 50 s⁻¹, DO–SMC settles slowly (2.26 s). The plateau e ≈ k<sub>s</sub>/c<sub>v</sub> = 2.4 V lies outside the ±2 V band, so the error only settles once the wound-up surface returns to the boundary layer (Section 2). For c<sub>v</sub> ≥ 100 s⁻¹ the plateau is inside the band.

## 6. Allocation variant

| Allocation | PI | Robust MPC | DO-SMC |
|---|---|---|---|
| paper_literal_eq24_27 | FAILED(bus out of range), max\|e\|=199.59 V | FAILED(bus out of range), max\|e\|=199.54 V | FAILED(bus out of range), max\|e\|=199.49 V |
| redistribute | ok, max\|e\|=45.94 V | ok, max\|e\|=3.62 V | ok, max\|e\|=43.16 V |

- **`paper_literal_eq24_27` (`alloc_mode: 0`):** Eqs. 24–27 implemented as written, with i<sub>sc</sub><sup>&#42;</sup> = i<sub>HESS</sub><sup>&#42;</sup> − i<sub>b</sub><sup>&#42;</sup> taken from the unsaturated battery reference.
  - Once the battery saturates at 80 A, the part of the battery reference above the limit is assigned to neither source.
  - The DC bus collapses at ≈1.39 s for all three controllers.
- **`redistribute` (`alloc_mode: 1`, default):** after saturation, the shortfall is passed to the source that still has headroom. This version is used for all other results.

## 7. Switched PWM model and current ripple

Median peak-to-peak inductor-current ripple per switching period (`data/processed/switched_metrics.json`):

| Window | Battery ripple (A), PI / MPC / DO–SMC | SC ripple (A), PI / MPC / DO–SMC |
|---|---|---|
| Idle, 0.3–0.9 s | 2.50 / 2.50 / 2.50 | 4.63 / 4.75 / 4.75 |
| Drive, 2.0–3.5 s | 2.62 / 2.62 / 2.62 | 4.76 / 4.76 / 4.76 |
| Regeneration, 4.7–5.3 s | 2.37 / 2.37 / 2.37 | 4.70 / 4.70 / 4.70 |

The ripple is set by L, f<sub>sw</sub>, the source voltage and the duty ratio. It is practically independent of the outer voltage controller, and it matches the analytic value v·d·T<sub>s</sub>/L (Section 10). The averaged and switched models also give the same max. deviation for DO–SMC: 43.21 V and 43.22 V.

## 8. Computation time

Median wall time of one full controller update (outer loop, allocation, inner loops). Each figure is the median of 7 repeats of 200,000 updates inside a compiled loop on the 2.1 GHz Xeon (`data/processed/timing.json`):

| Controller | Median (µs) | Min–max (µs) | Share of updates with an active QP |
|---|---:|---:|---:|
| PI | 0.196 | 0.187–0.228 | – |
| Robust MPC | 0.696 | 0.649–0.843 | 1.5 % |
| DO–SMC | 0.175 | 0.169–0.183 | – |
| Robust MPC, constraints forced active | 5.577 | 5.419–5.959 | 93.6 % |

- **The nominal simulations never activated the QP constraints** (`qp_active_frac` = 0 in all nominal runs). In those runs the MPC acts as "D̂ compensation + LQR", and its cost is dominated by the unconstrained solve.
- **The extra MPC cost appears only when constraints are active:** 5.6 µs vs 0.17 µs for DO–SMC.
- **These are relative indicators** for compiled code on a server CPU, not embedded/DSP execution times.

## 9. Integration-step convergence

| plant step | max\|e\| PI | max\|e\| Robust MPC | max\|e\| DO-SMC | ib_pk PI | ib_pk Robust MPC | ib_pk DO-SMC |
|---|---|---|---|---|---|---|
| n_sub=10 (h=5.00 us) | 45.9431 | 3.6151 | 43.1644 | 80.1198 | 80.1194 | 80.1197 |
| n_sub=20 (h=2.50 us) | 45.9431 | 3.5792 | 43.1644 | 80.1198 | 80.1194 | 80.1197 |
| n_sub=40 (h=1.25 us) | 45.9431 | 3.6186 | 43.1644 | 80.1198 | 80.1194 | 80.1197 |

Halving the plant step twice (5 → 1.25 µs) changes the max. deviation by less than 0.1 %.

## 10. Verification

`python tests/verify.py` → [`results/verification.json`](../results/verification.json):

| # | Check | Result |
|---|---|---|
| 1 | Parameter-index table consistent between Python and the numba kernel | pass |
| 2 | NDO (Eqs. 13–14) alone, constant disturbance | final error 1.2·10⁻⁸, converges to 0 |
| 3 | NDO alone, ramp disturbance ρ = 5·10⁴ V/s² | steady-state error 200.0 V/s = ρ/λ |
| 4–6 | Metric functions on hand-computable signals | settling 0.1610 s (exact 0.1609), recovery 0.4606 s (0.4605), slew 500.0 A/s (500) |
| 7 | Unconstrained MPC ≡ LQR, first move | relative deviation 7.3·10⁻¹⁴; poles −240, −100 s⁻¹ |
| 8 | Determinism and controller reset between runs | identical traces |
| 9 | Energy balance, averaged model | relative residual 1.1·10⁻¹⁴ |
| 10 | Energy balance, switched PWM model | relative residual 6.0·10⁻¹⁴ |
| 11 | PWM ripple vs. analytic v·d·T<sub>s</sub>/L (idle window) | battery 2.500 vs 2.499 A; SC 4.750 vs 4.688 A |
| 12 | Averaged vs. switched model, max. deviation | 43.21 vs 43.22 V |
| 13 | Integration step 5 µs vs 1.25 µs | relative change 9.7·10⁻⁴ |
| 14 | Observer bound (Eq. 17) in closed loop | \|D̃\|<sub>max</sub> = 4.62 kV/s ≤ ρ<sub>D</sub>/λ = 10.7 kV/s |
| 15 | *Info:* Eq. 38 with k<sub>s</sub> = 120 V/s | not satisfied (\|D̃\|<sub>max</sub> = 4.62 kV/s), reported, not asserted |
| 16 | Idle steady state before the first event | max \|e\| = 0.0016 V |

## 11. Assumptions and limitations

- **Assumed parameters.** Values the paper does not give are tagged `ASSUMED` in [`configs/nominal.yaml`](../configs/nominal.yaml). The most influential are c<sub>v</sub> = 100 s⁻¹, τ<sub>b</sub> = 0.2 s and the MPC configuration. Quantitative conclusions depend on these choices; the effects of c<sub>v</sub>, λ and k<sub>s</sub> are quantified by the sweeps.
- **Approximate load profiles.** They were reconstructed by eye from the paper's figures ([`src/hess/scenarios.py`](../src/hess/scenarios.py)) and should be replaced by measured drive-cycle data where available.
- **Offline simulation only:** no hardware-in-the-loop, dead-time, switching losses, thermal or ageing effects. The switched model resolves the duty ratio in 0.5 % steps (0.25 µs grid).
- **One MPC design among several.** The robust MPC (offset-free, restricted constraints after Chisci, Rossiter & Zappa, 2001) is one reasonable design; other formulations may perform differently.
