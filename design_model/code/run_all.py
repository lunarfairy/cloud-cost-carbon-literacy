"""Reproduce all Study 1 design-space tables, summary numbers, figures, and instructor materials.
Usage:
    python design_model/code/run_all.py [--fetch] [--draws 4000] [--shards 8] [--mc-draws 500] [--mc-shards 16] [--fig-dir PATH]
Fixed seeds: demand noise SEED=20261105; Monte Carlo draw i uses default_rng([SEED, offset + i])."""
import argparse
import json
import os
import subprocess
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RES = os.path.join(ROOT, "results")

import prices
import model as M
import analyses as A
import carbon as C
import pipeline as P
import figures as F
import compute_table2 as T2
from config import REGIONS


def run_lever_mc(n_draws, n_shards, levers):
    mc_dir = os.path.join(RES, "mc_lever_shards")
    os.makedirs(mc_dir, exist_ok=True)
    with open(os.path.join(mc_dir, "levers.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump([dict(lever=l, decision=d, change=c) for l, d, c in levers], f, indent=1)
    procs, outs = [], []
    for k in range(n_shards):
        out = os.path.join(mc_dir, f"shard_{k}.parquet")
        outs.append(out)
        procs.append(subprocess.Popen([sys.executable, os.path.join(HERE, "mc_lever_worker.py"),
                                       str(k), str(n_shards), str(n_draws), out]))
    if any(pr.wait() != 0 for pr in procs):
        raise RuntimeError("Single-lever MC shards failed")
    mc = pd.concat([pd.read_parquet(o) for o in outs], ignore_index=True).sort_values(["draw", "lever"]).reset_index(drop=True)
    shutil.rmtree(mc_dir, ignore_errors=True)
    return mc


import shutil


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fetch", action="store_true", help="Re-download raw snapshot if missing")
    ap.add_argument("--draws", type=int, default=4000, help="Single-lever MC draws at reference design")
    ap.add_argument("--shards", type=int, default=8, help="Worker processes for single-lever MC")
    ap.add_argument("--mc-draws", type=int, default=500, help="Joint coefficient MC draws over full factorial")
    ap.add_argument("--mc-shards", type=int, default=16, help="Worker processes for joint MC")
    ap.add_argument("--reuse-mc", action="store_true", help="Reuse results/mc_headline/shard_*.parquet if present")
    ap.add_argument("--instructor-draws", type=int, default=1000)
    ap.add_argument("--fig-dir", default=os.path.abspath(os.path.join(ROOT, "..", "outputs", "figures")))
    args = ap.parse_args()

    os.makedirs(RES, exist_ok=True)
    if args.fetch:
        subprocess.run([sys.executable, os.path.join(HERE, "fetch_data.py")], check=True)
    if not os.path.exists(os.path.join(ROOT, "data", "derived", "boavizta_embodied_2p5p0.csv")):
        raise SystemExit("Missing data/derived/boavizta_embodied_2p5p0.csv")

    p = M.PARAMS
    dfp, attrs = prices.load_prices()
    dfp.to_csv(os.path.join(RES, "unit_prices.csv"), index=False, lineterminator="\n")
    pr = prices.price_lookup(dfp)
    prof = M.demand_profile(p)
    full, aux = M.evaluate(p, pr, attrs, prof=prof)

    levers, _ = A.ref_lever_definitions(full)
    mc = run_lever_mc(args.draws, args.shards, levers)

    P.N.clear()
    P.put("meta.seed", M.SEED)
    P.put("meta.lever_mc_draws", int(mc.draw.nunique()))
    P.put("meta.instructor_draws", args.instructor_draws)
    P.run(ROOT, full, aux, mc_draws=args.mc_draws, mc_shards=args.mc_shards, reuse_mc=args.reuse_mc, lever_mc=mc)
    shutil.rmtree(os.path.join(RES, "mc_headline"), ignore_errors=True)

    t2 = T2.compute(os.path.join(RES, "design_space.parquet"))
    with open(os.path.join(RES, "table2_summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(t2, f, indent=2)

    F.render_all(ROOT, args.fig_dir)
    subprocess.run([sys.executable, os.path.join(HERE, "make_instructor_module.py"),
                    "--draws", str(args.instructor_draws)], check=True)

    inst = json.load(open(os.path.join(ROOT, "instructor", "instructor_summary.json"), encoding="utf-8"))
    P.put("S11.case1.cost_change_pct", inst["case1"]["cost_change_pct"])
    for m, v in inst["case1"]["carbon_change_pct"].items():
        P.put(f"S11.case1.carbon_change_pct.{m}", v)
    for k, v in (inst["case1"].get("interval") or {}).items():
        for q in ("p05", "p50", "p95", "p_reduction"):
            P.put(f"S11.case1.interval.{k}.{q}", v[q])
    P.put("S11.case2.cost_change_pct", inst["case2"]["cost_change_pct"])
    for m, v in inst["case2"]["carbon_change_pct"].items():
        P.put(f"S11.case2.carbon_change_pct.{m}", v)
    for r in inst["rerank"]:
        for k, v in r.items():
            if k != "design":
                P.put(f"S11.rerank.{r['design']}.{k}", v)

    with open(os.path.join(RES, "summary_numbers.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(sorted(P.N.items())), f, indent=1, default=str)


if __name__ == "__main__":
    main()
