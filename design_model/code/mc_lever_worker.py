"""Single-lever Monte Carlo shard worker (4,000 draws at the reference design).
Draw i uses numpy default_rng([SEED, i]), so results do not depend on sharding.
Usage: python mc_lever_worker.py <shard> <n_shards> <n_draws> <out.parquet>"""
import os, sys, json
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices, model as M, analyses as A


def main(shard, n_shards, n_draws, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    df_p, attrs = prices.load_prices()
    pr = prices.price_lookup(df_p)
    p = M.PARAMS
    prof = M.demand_profile(p)
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), "levers.json"), encoding="utf-8") as f:
        levers = [(r["lever"], r["decision"], r["change"]) for r in json.load(f)]
    kw = A.mc_subset_kwargs(levers)
    coef0 = M.build_coef(p)
    rows = []
    for i in range(shard, n_draws, n_shards):
        rng = np.random.default_rng([M.SEED, i])
        q = M.perturb(p, rng, coef0)
        d, _ = M.evaluate(q, pr, attrs, prof=prof, **kw)
        e = A.ref_lever_effects_once(d, levers)
        e["draw"] = i
        e["pue"] = q["pue"]; e["cdn_hit"] = q["cdn_hit"]
        for f, v in q["perf"].items():
            e[f"perf_{f}"] = v
        r0 = A.pick_ref(d)
        e["ref_cost"] = r0.cost_total
        for m in M.METHODS:
            e[f"ref_co2_{m}"] = r0[f"co2_{m}"]
        rows.append(e)
    pd.concat(rows, ignore_index=True).to_parquet(out, index=False)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
