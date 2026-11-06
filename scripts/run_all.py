#!/usr/bin/env python3
"""Reproduce every figure/table of the HESS DO-SMC study from scratch.

    python scripts/run_all.py all            # everything (~10 min on 2 cores; Monte Carlo dominates)
    python scripts/run_all.py nominal        # nominal transient + urban runs
    python scripts/run_all.py montecarlo     # paired Monte Carlo
    python scripts/run_all.py sweeps         # lambda / ks / cv / allocation / timestep
    python scripts/run_all.py switched       # switched-PWM runs (current ripple)
    python scripts/run_all.py timing         # controller cost benchmark
    python scripts/run_all.py report         # tables + figures from saved data only
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from hess import plots  # noqa: E402
from hess.design import design_mpc, dummy_mpc  # noqa: E402
from hess.metrics import energy_balance, run_metrics  # noqa: E402
from hess.params import CTRL_DOSMC, CTRL_MPC, CTRL_NAMES, CTRL_PI, build_params, load_config  # noqa: E402
from hess.scenarios import SCENARIOS  # noqa: E402
from hess.sim import run  # noqa: E402
from hess.timing import bench  # noqa: E402

CFG_PATH = os.path.join(ROOT, "configs", "nominal.yaml")
RAW = os.path.join(ROOT, "data", "raw")
PROC = os.path.join(ROOT, "data", "processed")
FIG = os.path.join(ROOT, "results", "figures")
TAB = os.path.join(ROOT, "results", "tables")
CTRLS = [CTRL_PI, CTRL_MPC, CTRL_DOSMC]
NOMINAL_SEED = 1


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=float)


def load_run(stem, group):
    d = dict(np.load(os.path.join(RAW, group, stem + ".npz")))
    d = {k: v.astype(np.float64) for k, v in d.items()}
    with open(os.path.join(RAW, group, stem + ".json")) as f:
        meta = json.load(f)
    return d, meta


# ---------------------------------------------------------------- nominal
def do_nominal(cfg):
    res = {}
    for sname, le in (("transient", cfg["timing"]["log_every_transient"]["value"]),
                      ("urban", cfg["timing"]["log_every_urban"]["value"])):
        sc = SCENARIOS[sname]()
        res[sname] = {}
        for c in CTRLS:
            d, m = run(cfg, c, sc, seed=NOMINAL_SEED, log_every=le,
                       out_dir=os.path.join(RAW, "nominal"), tag="nom_")
            met = run_metrics(d, m, sc)
            met["energy_balance"] = energy_balance(m, m["params"]["Cdc"], m["params"]["Lb"],
                                                   m["params"]["Lsc"], m["params"]["vref"],
                                                   m["params"]["vsc0"])
            met["file"] = m["file"]; met["wall_time_s"] = m["wall_time_s"]
            met["mpc_design"] = m["mpc_design"]
            res[sname][CTRL_NAMES[c]] = met
            print(f"[nominal] {sname:9s} {CTRL_NAMES[c]:11s} {m['status']}  "
                  f"maxdev={met['global']['max_dev_V']:.2f} V  ib_pk={met['global']['ib_peak_A']:.1f} A  "
                  f"({m['wall_time_s']:.1f} s)")
    dump(res, os.path.join(PROC, "nominal_metrics.json"))


# ---------------------------------------------------------------- Monte Carlo
def _mc_draw(cfg, i):
    mc = cfg["montecarlo"]
    rng = np.random.default_rng(mc["base_seed"] + i)
    ov = {}
    for k, rel in mc["rel_uniform"].items():
        f = 1.0 + rel * rng.uniform(-1.0, 1.0)
        if k == "load_scale":
            ov["load_scale"] = f
        else:
            ov[k] = cfg["plant"][k]["value"] * f
    return ov


def _mc_job(args):
    sname, c, i = args
    cfg = load_config(CFG_PATH)
    sc = SCENARIOS[sname]()
    ov = _mc_draw(cfg, i)
    seed = cfg["montecarlo"]["base_seed"] + i
    le = 1 if sname == "transient" else 4
    d, m = run(cfg, c, sc, seed=seed, overrides=ov, log_every=le)
    met = run_metrics(d, m, sc)
    # store decimated raw data (every 20 logged samples) for traceability
    grp = os.path.join(RAW, f"mc_{sname}")
    os.makedirs(grp, exist_ok=True)
    stem = f"{sname}_{CTRL_NAMES[c].replace(' ', '').replace('-', '')}_mc{i:02d}"
    np.savez_compressed(os.path.join(grp, stem + ".npz"),
                        **{k: v[::20].astype(np.float32) for k, v in d.items()})
    m["file"] = stem; m["raw_decimation"] = 20
    dump(m, os.path.join(grp, stem + ".json"))
    return sname, CTRL_NAMES[c], i, ov, met


def do_montecarlo(cfg, nproc=2):
    n = int(cfg["montecarlo"]["n_runs"])
    jobs = [(s, c, i) for s in ("transient", "urban") for c in CTRLS for i in range(n)]
    t0 = time.time()
    with Pool(nproc) as pool:
        out = pool.map(_mc_job, jobs, chunksize=1)
    res = {}
    for sname, cname, i, ov, met in out:
        res.setdefault(sname, {}).setdefault(cname, []).append({"i": i, "overrides": ov, "metrics": met})
    for s in res:
        for c in res[s]:
            res[s][c].sort(key=lambda r: r["i"])
    dump(res, os.path.join(PROC, "montecarlo_metrics.json"))
    print(f"[mc] {len(jobs)} runs in {time.time() - t0:.0f} s")


# ---------------------------------------------------------------- sweeps
def do_sweeps(cfg):
    sc = SCENARIOS["transient"]()
    res = {"lam": {}, "ks": {}, "cv": {}, "alloc": {}, "timestep": {}}
    for lam in cfg["sweep"]["lam"]:
        d, m = run(cfg, CTRL_DOSMC, sc, noise=False, overrides={"lam": lam})
        res["lam"][str(lam)] = run_metrics(d, m, sc)
    for ks in [120, 500, 1000, 2000, 5000]:
        ov = {"ks": ks, "phi": ks / 240.0}   # keeps boundary-layer slope ks/phi = 240 1/s
        d, m = run(cfg, CTRL_DOSMC, sc, noise=False, overrides=ov)
        res["ks"][str(ks)] = run_metrics(d, m, sc)
    for cv in [50, 100, 200, 400]:
        r = {}
        for c in (CTRL_PI, CTRL_DOSMC):   # PI gains follow cv (same small-signal poles)
            d, m = run(cfg, c, sc, noise=False, overrides={"cv": cv})
            r[CTRL_NAMES[c]] = run_metrics(d, m, sc)
        res["cv"][str(cv)] = r
    for mode, lab in ((0, "paper_literal_eq24_27"), (1, "redistribute")):
        r = {}
        for c in CTRLS:
            d, m = run(cfg, c, sc, noise=False, overrides={"alloc_mode": mode})
            r[CTRL_NAMES[c]] = run_metrics(d, m, sc)
        res["alloc"][lab] = r
    for nsub in (10, 20, 40):
        r = {}
        for c in CTRLS:
            d, m = run(cfg, c, sc, noise=False, overrides={"n_sub": nsub})
            r[CTRL_NAMES[c]] = run_metrics(d, m, sc)
        res["timestep"][str(nsub)] = r
    dump(res, os.path.join(PROC, "sweeps_metrics.json"))
    print("[sweeps] done")


# ---------------------------------------------------------------- switched
def do_switched(cfg):
    sc = SCENARIOS["transient"]()
    res = {}
    for c in CTRLS:
        d, m = run(cfg, c, sc, seed=NOMINAL_SEED, switched=True, log_every=1,
                   out_dir=os.path.join(RAW, "switched"), tag="sw_")
        met = run_metrics(d, m, sc)
        met["energy_balance"] = energy_balance(m, m["params"]["Cdc"], m["params"]["Lb"],
                                               m["params"]["Lsc"], m["params"]["vref"], m["params"]["vsc0"])
        met["file"] = m["file"]; met["wall_time_s"] = m["wall_time_s"]
        res[CTRL_NAMES[c]] = met
        print(f"[switched] {CTRL_NAMES[c]:11s} {m['status']} ripple={met.get('ripple')} ({m['wall_time_s']:.0f} s)")
    dump(res, os.path.join(PROC, "switched_metrics.json"))


# ---------------------------------------------------------------- timing
def do_timing(cfg):
    import platform
    res = {"machine": platform.processor() or platform.machine(), "note":
           "compiled numba loop on a desktop/server CPU; relative indicator only"}
    N = int(cfg["control"]["mpc_N"]["value"]); wmax = float(cfg["control"]["mpc_wmax"]["value"])
    for c in CTRLS:
        p = build_params(cfg, c)
        mpc = design_mpc(p, N, wmax) if c == CTRL_MPC else dummy_mpc()
        res[CTRL_NAMES[c]] = bench(p, mpc)
    # MPC with input constraints forced active (worst-case branch of the QP)
    p = build_params(cfg, CTRL_MPC, overrides={"Ibmax": 3.0, "Iscmax": 3.0})
    res["Robust MPC (constraints active)"] = bench(p, design_mpc(p, N, wmax), vdc_amp=30.0)
    dump(res, os.path.join(PROC, "timing.json"))
    print("[timing]", json.dumps(res, indent=1))


# ---------------------------------------------------------------- report
def _fmt(x, nd=2):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return f"{x:.{nd}f}"


def do_report(cfg):
    plots.style()
    os.makedirs(FIG, exist_ok=True); os.makedirs(TAB, exist_ok=True)
    nom = json.load(open(os.path.join(PROC, "nominal_metrics.json")))
    sw = json.load(open(os.path.join(PROC, "switched_metrics.json"))) if os.path.exists(os.path.join(PROC, "switched_metrics.json")) else None
    tim = json.load(open(os.path.join(PROC, "timing.json"))) if os.path.exists(os.path.join(PROC, "timing.json")) else None

    # ---------- figures from nominal raw data (time series; not stored in git)
    for sname in ("transient", "urban"):
        stems = [nom[sname][cname]["file"] for cname in plots.ORDER]
        missing = [s for s in stems if not os.path.exists(os.path.join(RAW, "nominal", s + ".npz"))]
        if missing:
            print(f"[report] raw time series for '{sname}' not found in data/raw/nominal/ -> "
                  "skipping its time-series figures (run `python scripts/run_all.py nominal` "
                  "or unpack the raw-data release; see data/README.md)")
            continue
        runs = {}
        for cname in plots.ORDER:
            d, _ = load_run(nom[sname][cname]["file"], "nominal")
            runs[cname] = d
        if sname == "transient":
            plots.fig_load(runs, os.path.join(FIG, "fig02_load_transient"))
            plots.fig_vdc(runs, os.path.join(FIG, "fig03_vdc_transient"))
            plots.fig_current(runs, os.path.join(FIG, "fig04_ib_transient"), "iLb",
                              r"Battery current $i_b$ (A)", cfg["limits"]["Ibmax"]["value"])
            plots.fig_current(runs, os.path.join(FIG, "fig05_isc_transient"), "iLsc",
                              r"SC current $i_{sc}$ (A)", cfg["limits"]["Iscmax"]["value"])
            plots.fig_disturbance(runs, os.path.join(FIG, "fig06_disturbance_estimate"))
        else:
            plots.fig_load(runs, os.path.join(FIG, "fig07_load_urban"))
            plots.fig_soc(runs, os.path.join(FIG, "fig08_soc_urban"))
            plots.fig_vdc(runs, os.path.join(FIG, "fig09_vdc_urban"), zooms=((21.8, 23.0), (32.8, 34.0)))

    # ---------- Table 2: transient benchmark (this simulation)
    rows = []
    hdr = ["Performance index", "PI", "Robust MPC", "DO-SMC"]
    T = nom["transient"]
    def row(label, f):
        rows.append([label] + [f(n) for n in plots.ORDER])
    row("Max. voltage deviation, t>=0.5 s (V)", lambda n: _fmt(T[n]["global"]["max_dev_V"]))
    row("Max. voltage deviation, accel. event (V)", lambda n: _fmt(T[n]["events"]["accel"]["max_dev_V"]))
    row("Max. voltage deviation, regen. event (V)", lambda n: _fmt(T[n]["events"]["regen"]["max_dev_V"]))
    row("Settling time ±2 V, accel. (s)", lambda n: _fmt(T[n]["events"]["accel"]["settle_s"], 3))
    row("Settling time ±2 V, regen. (s)", lambda n: _fmt(T[n]["events"]["regen"]["settle_s"], 3))
    row("RMS voltage error, t>=0.5 s (V)", lambda n: _fmt(T[n]["global"]["rms_e_V"], 3))
    row("Battery-current peak |i_b| (A)", lambda n: _fmt(T[n]["global"]["ib_peak_A"], 1))
    row("Max battery slew, 1 ms avg (A/s)", lambda n: _fmt(T[n]["global"]["ib_slew_max_Aps"], 0))
    row("SC current recovery to 10 % peak, accel. (s)", lambda n: _fmt(T[n]["events"]["accel"]["isc_recovery_s"], 3))
    row("SC current recovery to 10 % peak, regen. (s)", lambda n: _fmt(T[n]["events"]["regen"]["isc_recovery_s"], 3))
    if sw:
        row("Battery ripple p-p, switched model, 2-3.5 s (A)",
            lambda n: _fmt(sw[n]["ripple"]["drive_2.0-3.5s"]["rip_b_pp_A"], 2))
        row("SC ripple p-p, switched model, 2-3.5 s (A)",
            lambda n: _fmt(sw[n]["ripple"]["drive_2.0-3.5s"]["rip_sc_pp_A"], 2))
    if tim:
        row("Controller update time, median (us)", lambda n: _fmt(tim[n]["median_us"], 3))
    row("Current-limit violation (>1 % over limit)", lambda n: "Yes" if T[n]["global"]["constraint_violation"] else "No")
    row("Max |i_b| above limit (A)", lambda n: _fmt(T[n]["global"]["ib_over_A"], 2))
    row("Max NDO error |D~| (V/s)", lambda n: _fmt(T[n]["global"].get("Dtilde_max_Vps"), 0) if n != "PI" else "–")
    row("Status", lambda n: T[n]["status"])
    _write_table(rows, hdr, os.path.join(TAB, "table2_simulated_transient"))

    # urban table
    U = nom["urban"]
    rows = []
    def urow(label, f):
        rows.append([label] + [f(n) for n in plots.ORDER])
    urow("Max. voltage deviation (V)", lambda n: _fmt(U[n]["global"]["max_dev_V"]))
    urow("RMS voltage error (V)", lambda n: _fmt(U[n]["global"]["rms_e_V"], 3))
    urow("Battery-current peak (A)", lambda n: _fmt(U[n]["global"]["ib_peak_A"], 1))
    urow("Battery RMS current (A)", lambda n: _fmt(U[n]["global"]["ib_rms_A"], 2))
    urow("Battery Ah throughput (Ah)", lambda n: _fmt(U[n]["global"]["ib_Ah_throughput"], 4))
    urow("Final battery SOC (%)", lambda n: _fmt(100 * U[n]["global"]["soc_b_final"], 3))
    urow("Min SC voltage (V)", lambda n: _fmt(U[n]["global"]["vsc_min_V"], 1))
    urow("Current-limit violation", lambda n: "Yes" if U[n]["global"]["constraint_violation"] else "No")
    _write_table(rows, hdr, os.path.join(TAB, "table3_simulated_urban"))

    # ---------- Monte Carlo
    mcp = os.path.join(PROC, "montecarlo_metrics.json")
    if os.path.exists(mcp):
        mc = json.load(open(mcp))
        for sname in mc:
            tbl = {}
            keys = [("max_dev_V", "global"), ("rms_e_V", "global"), ("ib_peak_A", "global")]
            if sname == "transient":
                keys += [("settle_accel", None)]
            for cname in plots.ORDER:
                L = mc[sname][cname]
                tbl[cname] = {
                    "max_dev_V": np.array([r["metrics"]["global"]["max_dev_V"] for r in L]),
                    "rms_e_V": np.array([r["metrics"]["global"]["rms_e_V"] for r in L]),
                    "ib_peak_A": np.array([r["metrics"]["global"]["ib_peak_A"] for r in L]),
                    "failed": int(sum(r["metrics"]["status"] != "ok" for r in L)),
                    "violation": int(sum(r["metrics"]["global"]["constraint_violation"] for r in L)),
                }
                if sname == "transient":
                    tbl[cname]["settle_accel"] = np.array([r["metrics"]["events"]["accel"]["settle_s"] for r in L])
            rows = []
            for met, lab in (("max_dev_V", "Max. voltage deviation (V)"), ("rms_e_V", "RMS voltage error (V)"),
                             ("ib_peak_A", "Battery-current peak (A)"), ("settle_accel", "Settling ±2 V accel. (s)")):
                if met not in tbl["PI"]:
                    continue
                rows.append([lab + " mean ± std [min, max]"] + [
                    f"{np.nanmean(tbl[n][met]):.3f} ± {np.nanstd(tbl[n][met], ddof=1):.3f} "
                    f"[{np.nanmin(tbl[n][met]):.3f}, {np.nanmax(tbl[n][met]):.3f}]" + (
                        f" (NaN={int(np.sum(~np.isfinite(tbl[n][met])))})" if np.any(~np.isfinite(tbl[n][met])) else "")
                    for n in plots.ORDER])
            rows.append(["Failed runs / total"] + [f"{tbl[n]['failed']}/{len(mc[sname][n])}" for n in plots.ORDER])
            rows.append(["Runs with current-limit violation"] + [f"{tbl[n]['violation']}" for n in plots.ORDER])
            # paired difference DO-SMC minus each baseline (max_dev)
            for base in ("PI", "Robust MPC"):
                dlt = tbl["DO-SMC"]["max_dev_V"] - tbl[base]["max_dev_V"]
                nn = len(dlt)
                from scipy import stats
                ci = stats.t.ppf(0.975, nn - 1) * np.std(dlt, ddof=1) / np.sqrt(nn)
                rows.append([f"Paired Δ max dev (DO-SMC − {base}) mean [95 % CI] (V)", "", "",
                             f"{np.mean(dlt):.3f} [{np.mean(dlt) - ci:.3f}, {np.mean(dlt) + ci:.3f}]"])
            _write_table(rows, hdr, os.path.join(TAB, f"table4_montecarlo_{sname}"))
            plots.fig_box(tbl, "max_dev_V", "Max. |v_dc−v*| (V)", os.path.join(FIG, f"fig10_mc_maxdev_{sname}"))

    # ---------- sweeps
    swp = os.path.join(PROC, "sweeps_metrics.json")
    if os.path.exists(swp):
        S = json.load(open(swp))
        lam = [float(k) for k in S["lam"]]
        plots.fig_sweep(lam, {"max |e| (V)": [S["lam"][k]["global"]["max_dev_V"] for k in S["lam"]]},
                        r"NDO gain $\lambda$ (1/s)", "Max. voltage deviation (V)", os.path.join(FIG, "fig11_sweep_lambda"))
        ks = [float(k) for k in S["ks"]]
        plots.fig_sweep(ks, {r"max $|\tilde D|$": [S["ks"][k]["global"]["Dtilde_max_Vps"] for k in S["ks"]],
                             r"$k_s$ (Eq. 38 needs $k_s>|\tilde D|_{max}$)": ks},
                        r"switching gain $k_s$ (V/s), $\phi_s=k_s/240$", "V/s", os.path.join(FIG, "fig12_sweep_ks_condition"))
        plots.fig_sweep(ks, {"max |e| (V)": [S["ks"][k]["global"]["max_dev_V"] for k in S["ks"]]},
                        r"switching gain $k_s$ (V/s), $\phi_s=k_s/240$", "Max. voltage deviation (V)",
                        os.path.join(FIG, "fig13_sweep_ks_maxdev"))
        rows = []
        for k in S["lam"]:
            g = S["lam"][k]["global"]
            rows.append([f"λ = {k}", _fmt(g["max_dev_V"]), _fmt(g["rms_e_V"], 3), _fmt(g["Dtilde_max_Vps"], 0)])
        _write_table(rows, ["DO-SMC, λ sweep", "max |e| (V)", "RMS e (V)", "max |D~| (V/s)"], os.path.join(TAB, "table5_sweep_lambda"))
        rows = []
        for k in S["ks"]:
            g = S["ks"][k]["global"]
            rows.append([f"ks = {k}, φ = {float(k)/240:.3f}", _fmt(g["max_dev_V"]), _fmt(g["rms_e_V"], 3),
                         _fmt(g["Dtilde_max_Vps"], 0), "yes" if float(k) > g["Dtilde_max_Vps"] else "no"])
        _write_table(rows, ["DO-SMC, ks sweep", "max |e| (V)", "RMS e (V)", "max |D~| (V/s)", "Eq.(38) ks>|D~|max"],
                     os.path.join(TAB, "table6_sweep_ks"))
        rows = []
        for k in S["cv"]:
            rows.append([f"cv = {k}"] + [_fmt(S["cv"][k][n]["global"]["max_dev_V"]) for n in ("PI", "DO-SMC")] +
                        [_fmt(S["cv"][k][n]["events"]["accel"]["settle_s"], 3) for n in ("PI", "DO-SMC")])
        _write_table(rows, ["cv (1/s)", "PI max|e| (V)", "DO-SMC max|e| (V)", "PI settle accel (s)", "DO-SMC settle accel (s)"],
                     os.path.join(TAB, "table7_sweep_cv"))
        rows = []
        for lab in S["alloc"]:
            rows.append([lab] + [f"{S['alloc'][lab][n]['status']}, max|e|={_fmt(S['alloc'][lab][n]['global']['max_dev_V'])} V"
                                 for n in plots.ORDER])
        _write_table(rows, ["Allocation"] + plots.ORDER, os.path.join(TAB, "table8_allocation_ablation"))
        rows = []
        for k in S["timestep"]:
            rows.append([f"n_sub={k} (h={50/float(k):.2f} us)"] +
                        [_fmt(S["timestep"][k][n]["global"]["max_dev_V"], 4) for n in plots.ORDER] +
                        [_fmt(S["timestep"][k][n]["global"]["ib_peak_A"], 4) for n in plots.ORDER])
        _write_table(rows, ["plant step"] + [f"max|e| {n}" for n in plots.ORDER] + [f"ib_pk {n}" for n in plots.ORDER],
                     os.path.join(TAB, "table9_timestep_convergence"))
    print("[report] tables ->", TAB, " figures ->", FIG)


def _md_cell(c):
    """Escape '|' (e.g. in '|i_b|') so GitHub-flavoured Markdown keeps the table columns."""
    return str(c).replace("|", "\\|")


def _write_table(rows, hdr, stem):
    import csv
    with open(stem + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    with open(stem + ".md", "w", encoding="utf-8") as f:
        f.write("| " + " | ".join(_md_cell(h) for h in hdr) + " |\n|" + "---|" * len(hdr) + "\n")
        for r in rows:
            f.write("| " + " | ".join(_md_cell(c) for c in r) + " |\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["all", "nominal", "montecarlo", "sweeps", "switched", "timing", "report"])
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args()
    cfg = load_config(CFG_PATH)
    t0 = time.time()
    if a.what in ("all", "nominal"):
        do_nominal(cfg)
    if a.what in ("all", "sweeps"):
        do_sweeps(cfg)
    if a.what in ("all", "switched"):
        do_switched(cfg)
    if a.what in ("all", "timing"):
        do_timing(cfg)
    if a.what in ("all", "montecarlo"):
        do_montecarlo(cfg, a.nproc)
    if a.what in ("all", "report"):
        do_report(cfg)
    print(f"total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
