"""Joint coefficient-uncertainty Monte Carlo for the headline summaries.
Draw i uses numpy default_rng([SEED, 1_000_000 + i]) and model.perturb (same ranges as the single-lever MC: CCF min/max
watts per architecture, PUE, embodied scale per source x family, grid-factor scale per method x region, relative
per-vCPU throughput, CDN hit ratio, RDS RI discount scale, spot price scale). Every draw re-evaluates the full factorial
(prices fixed at the snapshot) and recomputes feasibility, endpoints, penalties, tau_b and region shares.
usage: python mc_headline_worker.py <shard> <n_shards> <n_draws> <out.parquet>"""
import os, sys
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[v] = "1"
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices, model as M, analyses as A1

SCENS = ["USE", "WEU", "AU"]
METHODS = ["LB_CCF", "LB_BZ", "MB_LIST_RES", "MB_RES_ALL"]
TAU_METHODS = ["LB_CCF", "MB_LIST_RES"]


def summarise_draw(df, i):
    rows = []
    for scen in SCENS:
        for av in ("HA", "ANY"):
            d = A1.feasible(df, scen, "150", av)
            base = dict(draw=i, scenario=scen, avail=av, n_feasible=len(d))
            if len(d) == 0:
                rows.append(base); continue
            base["region_share_cost"] = A1.main_effect_share(d, "cost_total", "region")
            base["region_share_carbon_LB_CCF"] = A1.main_effect_share(d, "co2_LB_CCF", "region")
            for m in METHODS:
                col = A1.ccol(m)
                e = A1.endpoints(d, col)
                r = dict(base, method=m, **{k: e[k] for k in (
                    "cost_min_usd", "carbon_min_kg", "n_cost_tied", "n_carbon_tied", "eff_cost_endpoint_carbon_kg",
                    "cost_tied_carbon_max_kg", "penalty_eff_pct", "penalty_worst_cost_tied_pct", "premium_eff_pct",
                    "eff_carbon_endpoint_region", "eff_cost_endpoint_region", "eff_carbon_endpoint_design",
                    "eff_cost_endpoint_design", "carbon_tied_regions")})
                if m in TAU_METHODS:
                    k = A1.kendall_detail(d.cost_total.values, d[col].values)
                    r["tau_b"] = k["tau_b"]; r["discordant_share_untied"] = k["discordant_share_untied"]
                rows.append(r)
    return rows


def main(shard, n_shards, n_draws, out):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    df_p, attrs = prices.load_prices()
    pr = prices.price_lookup(df_p)
    p = M.PARAMS
    prof = M.demand_profile(p)
    coef0 = M.build_coef(p)
    rows = []
    for i in range(shard, n_draws, n_shards):
        rng = np.random.default_rng([M.SEED, 1_000_000 + i])
        q = M.perturb(p, rng, coef0)
        d, aux = M.evaluate(q, pr, attrs, prof=prof, scenarios=SCENS)
        d = A1.add_extra_carbon(d, aux["coef"])
        rows += summarise_draw(d, i)
        pd.DataFrame(rows).to_parquet(out + ".partial", index=False)
    pd.DataFrame(rows).to_parquet(out, index=False)
    if os.path.exists(out + ".partial"):
        os.remove(out + ".partial")


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
