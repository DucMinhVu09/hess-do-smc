#!/usr/bin/env python3
"""Verification checks: physics, numerics, metrics, reproducibility.
Writes results/verification.json and prints PASS/FAIL per check.
Run:  python tests/verify.py
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from hess import params as P  # noqa: E402
from hess.design import design_mpc  # noqa: E402
from hess.metrics import energy_balance, max_slew, recovery_time, run_metrics, settle_time  # noqa: E402
from hess.params import CTRL_DOSMC, CTRL_MPC, CTRL_PI, build_params, load_config  # noqa: E402
from hess.scenarios import transient  # noqa: E402
from hess.sim import run  # noqa: E402

cfg = load_config(os.path.join(ROOT, "configs", "nominal.yaml"))
R = {}


def check(name, ok, **info):
    R[name] = {"pass": bool(ok), **{k: (float(v) if isinstance(v, (np.floating, float, int)) else v)
                                     for k, v in info.items()}}
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {info}")


# 0. parameter index table consistent
check("param_index_consistency", all(getattr(P, n.upper()) == i for i, n in enumerate(P.NAMES)))

# 1. NDO equations (13)-(14) in isolation: constant and ramp disturbance
lam, Ts, C = 250.0, 5e-5, 2.2e-3
for kind in ("const", "ramp"):
    e, z = 0.0, 0.0
    rho = 5e4
    errs = []
    for k in range(int(0.1 / Ts)):
        t = k * Ts
        D = 1000.0 if kind == "const" else rho * t
        Dhat = z + lam * e
        u = 0.0
        z = z + Ts * (-lam * z - lam * (u / C + lam * e))
        e = e + Ts * (u / C + D)
        errs.append(D - Dhat)
    errs = np.array(errs)
    if kind == "const":
        check("ndo_const_converges", abs(errs[-1]) < 1e-6 * 1000, final_err=errs[-1],
              expected="(1-lam*Ts)^k decay -> 0")
    else:
        check("ndo_ramp_steady_error_equals_rho_over_lam", abs(errs[-1] - rho / lam) / (rho / lam) < 0.02,
              final_err=errs[-1], rho_over_lam=rho / lam)

# 2. metric functions on hand-computable signals
t = np.arange(0, 1, 1e-4)
e = 10 * np.exp(-t / 0.1)
st = settle_time(t, e, 0.0, 1.0, band=2.0)
check("metric_settle_time", abs(st - 0.1 * np.log(5)) < 2e-4, got=st, expected=0.1 * np.log(5))
rt = recovery_time(t, 100 * np.exp(-t / 0.2), 0.0, 1.0, frac=0.1)
check("metric_recovery_time", abs(rt - 0.2 * np.log(10)) < 2e-4, got=rt, expected=0.2 * np.log(10))
sl = max_slew(t, 500.0 * t, win_s=1e-3)
check("metric_max_slew_ramp", abs(sl - 500.0) < 1.0, got=sl, expected=500.0)

# 3. unconstrained MPC == LQR (first move)
p = build_params(cfg, CTRL_MPC)
mpc = design_mpc(p, 20, 2000.0)
xs = np.random.default_rng(0).normal(size=(20, 2)) * [5.0, 0.01]
dev = max(abs((-(mpc["Hinv"] @ mpc["F"] @ x))[0] - (-(mpc["K"] @ x))) / (1 + abs(mpc["K"] @ x)) for x in xs)
check("mpc_unconstrained_equals_lqr", dev < 1e-8, rel_dev=dev, poles=str(mpc["info"]["achieved_poles_s"]))

sc = transient()
# 4. determinism and controller reset independence
d1, m1 = run(cfg, CTRL_DOSMC, sc, seed=7)
_ = run(cfg, CTRL_PI, sc, seed=7)
d2, m2 = run(cfg, CTRL_DOSMC, sc, seed=7)
check("determinism_and_reset", np.array_equal(d1["vdc"], d2["vdc"]) and np.array_equal(d1["iLb"], d2["iLb"]))

# 5. energy balance (averaged and switched)
for sw in (False, True):
    d, m = run(cfg, CTRL_DOSMC, sc, seed=1, switched=sw)
    eb = energy_balance(m, m["params"]["Cdc"], m["params"]["Lb"], m["params"]["Lsc"],
                        m["params"]["vref"], m["params"]["vsc0"])
    check(f"energy_balance_{'switched' if sw else 'averaged'}", eb["rel_residual"] < 1e-6, **eb)
    if sw:
        dsw = d
    else:
        davg = d

# 6. switched-model ripple vs analytic  di_pp = v_src * d * Ts / L  (idle window)
m_idle = (dsw["t"] > 0.3) & (dsw["t"] < 0.9)
vb = np.median(dsw["vb_t"][m_idle]); db = np.median(dsw["db"][m_idle])
ana_b = vb * db * 5e-5 / cfg["plant"]["Lb"]["value"]
sim_b = np.median(dsw["rip_b_pp"][m_idle])
vsc = np.median(dsw["vC_sc"][m_idle]); ds = np.median(dsw["dsc"][m_idle])
ana_s = vsc * ds * 5e-5 / cfg["plant"]["Lsc"]["value"]
sim_s = np.median(dsw["rip_sc_pp"][m_idle])
check("switched_ripple_vs_analytic", abs(sim_b - ana_b) / ana_b < 0.03 and abs(sim_s - ana_s) / ana_s < 0.03,
      battery_sim=sim_b, battery_analytic=ana_b, sc_sim=sim_s, sc_analytic=ana_s)

# 7. averaged vs switched model agreement (DO-SMC, same seed)
ma = run_metrics(davg, m, sc)["global"]
ms = run_metrics(dsw, m, sc)["global"]
check("averaged_vs_switched_maxdev", abs(ma["max_dev_V"] - ms["max_dev_V"]) / ma["max_dev_V"] < 0.05,
      averaged=ma["max_dev_V"], switched=ms["max_dev_V"])

# 8. timestep convergence (plant RK4 substeps), noise-free
vals = {}
for c in (CTRL_PI, CTRL_DOSMC, CTRL_MPC):
    r = []
    for ns in (10, 40):
        d, m = run(cfg, c, sc, noise=False, overrides={"n_sub": ns})
        r.append(run_metrics(d, m, sc)["global"]["max_dev_V"])
    vals[str(c)] = r
rel = max(abs(a - b) / abs(b) for a, b in vals.values())
check("timestep_convergence_maxdev", rel < 0.02, rel_change_10_vs_40=rel, values=str(vals))

# 9. observer bound (17) on the closed-loop simulation (noise-free DO-SMC)
d, m = run(cfg, CTRL_DOSMC, sc, noise=False)
tt = d["t"]; Dt = d["Dtrue"]; Dh = d["Dhat"]
dD = np.gradient(Dt, tt)
w = tt > 0.2
rho_obs = np.max(np.abs(dD[w]))
dtil = np.max(np.abs(Dt[w] - Dh[w]))
check("ndo_bound_eq17_closed_loop", dtil <= rho_obs / 250.0 * 1.05 + 1.0,
      max_Dtilde=dtil, rho_D_obs=rho_obs, rho_over_lambda=rho_obs / 250.0)

# 10. paper's sufficient condition (38): ks > |D~|max  — reported, not asserted
check("INFO_eq38_ks_gt_Dtilde_max_with_paper_ks", True, ks=120.0, Dtilde_max=dtil,
      satisfied="yes" if 120.0 > dtil else "no")

# 11. steady state before the first event: v_dc at reference
idle = (tt > 0.3) & (tt < 0.9)
check("idle_steady_state_vdc", np.max(np.abs(d["vdc"][idle] - 400)) < 0.5,
      max_abs_e_idle=np.max(np.abs(d["vdc"][idle] - 400)))

os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
with open(os.path.join(ROOT, "results", "verification.json"), "w") as f:
    json.dump(R, f, indent=1, default=str)
nf = sum(not v["pass"] for v in R.values())
print(f"\n{len(R) - nf}/{len(R)} checks passed")
sys.exit(1 if nf else 0)
