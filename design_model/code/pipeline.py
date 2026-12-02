"""Design-space analysis pipeline: computes headline frontiers, subgroup alignment, CDN boundary,
operational/embodied decomposition, crossed Boavizta, processor surface, market-based scenarios,
route-inflation and workload-profile sensitivities, lever robustness, and joint Monte Carlo summaries."""
import os, sys, json, time, subprocess
import numpy as np
import pandas as pd
from config import REGIONS, USER_SCENARIOS
import model as M, carbon as C, analyses as A1

N = {}   # flat numbers


def put(key, v):
    if isinstance(v, (np.floating, float)):
        v = None if not np.isfinite(v) else float(round(float(v), 6))
    elif isinstance(v, (np.integer,)):
        v = int(v)
    elif isinstance(v, (np.bool_,)):
        v = bool(v)
    N[key] = v


def _w(df, path):
    df.to_csv(path, index=False, lineterminator="\n")


def gamma_for_pmr(target, p):
    """Exponent gamma such that the transformed profile has peak-to-mean ratio = target (bisection)."""
    lo, hi = 0.05, 5.0
    for _ in range(60):
        g = 0.5 * (lo + hi)
        pr_ = M.demand_profile(dict(p, profile_gamma=g))
        pmr = pr_["s"].max() / pr_["s"].mean()
        if pmr < target:
            lo = g
        else:
            hi = g
    return 0.5 * (lo + hi)


def run_headline_mc(root, draws, shards, reuse):
    here = os.path.join(root, "code"); outd = os.path.join(root, "results", "mc_headline")
    os.makedirs(outd, exist_ok=True)
    outs = [os.path.join(outd, f"shard_{k}.parquet") for k in range(shards)]
    if not (reuse and all(os.path.exists(o) for o in outs)):
        env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
        procs = []
        for k, o in enumerate(outs):
            lg = open(os.path.join(outd, f"shard_{k}.log"), "w")
            procs.append(subprocess.Popen([sys.executable, os.path.join(here, "mc_headline_worker.py"), str(k), str(shards), str(draws), o],
                                          stdout=lg, stderr=subprocess.STDOUT, env=env))
        for p_ in procs:
            p_.wait()
        bad = [k for k, p_ in enumerate(procs) if p_.returncode != 0]
        if bad:
            raise RuntimeError(f"headline MC shards failed: {bad}")
    mc = pd.concat([pd.read_parquet(o) for o in outs], ignore_index=True).sort_values(["draw", "scenario", "avail", "method"])
    return mc.reset_index(drop=True)


def run(root, full, aux, mc_draws=500, mc_shards=16, reuse_mc=False, lever_mc=None):
    t0 = time.time()
    out = os.path.join(root, "results"); os.makedirs(out, exist_ok=True)
    coef = aux["coef"]; p = M.PARAMS
    full = A1.add_extra_carbon(full, coef)
    full = full.copy()
    full["feasible_none"] = full.available & full.cap_feasible
    for th in (150, 80):
        full[f"feasible_{th}"] = full["feasible_none"] & full[f"lat_ok_{th}"]
    keep = A1.KEYS + ["available", "cap_ok", "db_cap_ok", "cap_feasible", "ha_ok", "spot_peak_risk", "n_max",
                      "mean_n", "max_util", "db_max_util", "surplus_vcpu_h", "rtt_ms", "dist_km",
                      "lat_ok_none", "lat_ok_150", "lat_ok_80", "feasible_none", "feasible_150", "feasible_80",
                      "cost_web", "cost_db", "cost_s3", "cost_alb", "cost_egress", "cost_egress_nofree", "cost_total", "cost_total_nofree",
                      "gb_egress", "gb_edge", "inst_h", "db_inst_h", "kwh_web", "kwh_web_mem", "kwh_db", "kwh_db_mem", "kwh_db_storage", "kwh_s3",
                      "kwh_total", "emb_ccf_web", "emb_ccf_db", "emb_bz_web", "emb_bz_db", "emb_CCF", "emb_BZ"] + \
        [c for c in full.columns if c.startswith("op_") or c.startswith("co2_")]
    full[keep].to_parquet(os.path.join(out, "design_space.parquet"), index=False)
    put("meta.designs_total", len(full)); put("meta.designs_per_scenario", len(full) // 3)

    # ------------------------------------------------------------------ S1 headline grid (central)
    h, fr = A1.headline(full)
    _w(h, os.path.join(out, "headline.csv")); _w(fr, os.path.join(out, "frontier.csv"))
    for r in h.dropna(subset=["method"]).itertuples():
        k = f"S1.{r.scenario}.{r.threshold_ms}.{r.avail}.spot_{r.spot}.{r.method}"
        for f in ["n_feasible", "pareto_size", "cost_min_usd", "carbon_min_kg", "n_cost_tied", "n_carbon_tied", "cost_tied_regions",
                  "carbon_tied_regions", "eff_cost_endpoint_carbon_kg", "eff_cost_endpoint_region", "eff_cost_endpoint_design",
                  "cost_tied_carbon_max_kg", "penalty_eff_pct", "penalty_worst_cost_tied_pct",
                  "eff_carbon_endpoint_region", "eff_carbon_endpoint_design", "eff_carbon_endpoint_cost_usd", "premium_eff_pct",
                  "eff_carbon_endpoint_op_share", "tau_tau_b", "tau_tau_a", "tau_pairs_all", "tau_pairs_untied", "tau_pairs_tied_x",
                  "tau_pairs_tied_y", "tau_concordant", "tau_discordant", "tau_discordant_share_all", "tau_discordant_share_untied",
                  "feasible_regions"]:
            put(f"{k}.{f}", getattr(r, f))
    for (scen, th, av, m), g in fr.groupby(["scenario", "threshold_ms", "avail", "method"]):
        if m not in ("LB_CCF", "LB_BZ", "MB_LIST_RES", "MB_RES_ALL"):
            continue
        g = g.sort_values("cost_total").reset_index(drop=True)
        for i, r in g.iterrows():
            b = f"S1.frontier.{scen}.{th}.{av}.{m}.p{i}"
            put(f"{b}.cost_usd", r.cost_total); put(f"{b}.carbon_kg", r.carbon_kg)
            put(f"{b}.premium_pct", r.premium_vs_eff_cost_endpoint_pct); put(f"{b}.reduction_pct", r.reduction_vs_eff_cost_endpoint_pct)
            put(f"{b}.share_of_achievable_reduction", r.share_of_achievable_reduction); put(f"{b}.marginal_usd_per_kg", r.marginal_usd_per_kg)
            put(f"{b}.design", "|".join(str(r[k]) for k in A1.DEC)); put(f"{b}.n_designs_at_point", r.n_designs_at_point)
    for r in h[h.method.isna()].itertuples():
        put(f"S1.{r.scenario}.{r.threshold_ms}.{r.avail}.spot_{r.spot}.n_feasible", 0)


    # zero-premium regional swaps
    rs_rows = []
    for scen in USER_SCENARIOS:
        for av in ("HA", "ANY"):
            d = A1.feasible(full, scen, "150", av)
            s = A1.region_swap(d, "co2_LB_CCF"); s.update(scenario=scen, avail=av); rs_rows.append(s)
            for kk, vv in s.items():
                if kk not in ("scenario", "avail"):
                    put(f"S1.region_swap.{scen}.150.{av}.LB_CCF.{kk}", vv)
    _w(pd.DataFrame(rs_rows), os.path.join(out, "region_swap.csv"))

    # ------------------------------------------------------------------ S1b subgroup alignment
    al = []
    for av in ("HA", "ANY"):
        d = A1.feasible(full, "USE", "150", av)
        for g, sub in [("region", "region"), ("purchase", "purchase")]:
            for val, dd in d.groupby(sub):
                k = A1.kendall_detail(dd.cost_total.values, dd.co2_LB_CCF.values)
                al.append(dict(avail=av, subgroup=g, value=val, n=len(dd), tau_b=k["tau_b"], discordant_share_untied=k["discordant_share_untied"]))
        grp = ["region", "web", "policy", "db", "az", "cdn"]
        spread = d.groupby(grp).co2_LB_CCF.agg(lambda x: x.max() - x.min()).max()
        col = d.sort_values("cost_total").groupby(grp, as_index=False).first()
        k = A1.kendall_detail(col.cost_total.values, col.co2_LB_CCF.values)
        al.append(dict(avail=av, subgroup="collapsed_purchase_storage_min_cost", value="all", n=len(col), tau_b=k["tau_b"],
                       discordant_share_untied=k["discordant_share_untied"], max_carbon_spread_within_group=spread))
        k0 = A1.kendall_detail(d.cost_total.values, d.co2_LB_CCF.values)
        al.append(dict(avail=av, subgroup="pooled", value="all", n=len(d), tau_b=k0["tau_b"], discordant_share_untied=k0["discordant_share_untied"]))
    al = pd.DataFrame(al); _w(al, os.path.join(out, "alignment_subgroups.csv"))
    for r in al.itertuples():
        put(f"S1b.USE.150.{r.avail}.LB_CCF.{r.subgroup}.{r.value}.tau_b", r.tau_b)
        put(f"S1b.USE.150.{r.avail}.LB_CCF.{r.subgroup}.{r.value}.n", r.n)
        put(f"S1b.USE.150.{r.avail}.LB_CCF.{r.subgroup}.{r.value}.discordant_share_untied", r.discordant_share_untied)
    for av in ("HA", "ANY"):
        sub = al[(al.avail == av) & (al.subgroup == "region")]
        put(f"S1b.USE.150.{av}.LB_CCF.within_region.tau_b_min", sub.tau_b.min()); put(f"S1b.USE.150.{av}.LB_CCF.within_region.tau_b_max", sub.tau_b.max())
        put(f"S1b.USE.150.{av}.LB_CCF.collapsed.max_carbon_spread_within_group_kg",
            float(al[(al.avail == av) & (al.subgroup == "collapsed_purchase_storage_min_cost")].max_carbon_spread_within_group.iloc[0]))

    # ------------------------------------------------------------------ S2 CDN boundary
    cdn_rows, cdn_fp = [], []
    gridu = {"USE": coef["methods"]["LB_CCF"]["us-east-1"], "WEU": coef["methods"]["LB_CCF"]["eu-west-3"],
             "AU": coef["methods"]["LB_CCF"]["ap-southeast-2"]}
    INTENS = {"I0_ccf_networking_x0.1": 0.1 * coef["ccf"]["net_kwh_gb"], "I1_ccf_networking": coef["ccf"]["net_kwh_gb"],
              "I2_carbon_trust_fixed_network_2020": 0.0065}
    put("S2.intensity_kwh_per_gb.ccf_networking_coefficient", coef["ccf"]["net_kwh_gb"])
    put("S2.intensity_kwh_per_gb.carbon_trust_fixed_network_2020", 0.0065)
    pairs_all = []
    for scen in USER_SCENARIOS:
        for av in ("HA", "ANY"):
            d = A1.feasible(full, scen, "150", av)
            cp = A1.cdn_pairs(d)
            e = A1.endpoints(d, "co2_LB_CCF")
            dk = dict(zip(A1.DEC, e["eff_carbon_endpoint_design"].split("|")))
            at = cp
            for kk in ["region", "web", "policy", "purchase", "db", "az", "s3"]:
                at = at[at[kk] == dk[kk]]
            base = f"S2.{scen}.150.{av}.LB_CCF"
            row = dict(scenario=scen, avail=av, n_pairs=len(cp), n_reduction_gt_1pct=int((cp.d_carbon_pct < -1).sum()),
                       share_carbon_lower_with_cdn=float((cp.d_carbon_kg > 0).mean()),
                       d_carbon_kg_p05=cp.d_carbon_kg.quantile(.05), d_carbon_kg_median=cp.d_carbon_kg.median(),
                       d_carbon_kg_p95=cp.d_carbon_kg.quantile(.95), d_carbon_pct_median=cp.d_carbon_pct.median(),
                       share_cost_lower_with_cdn=float((cp.d_cost_pct < 0).mean()),
                       share_cost_lower_with_cdn_nofree=float((cp.d_cost_nofree_pct < 0).mean()),
                       d_cost_pct_median=cp.d_cost_pct.median(), d_cost_nofree_pct_median=cp.d_cost_nofree_pct.median(),
                       gb_edge_per_year=float(cp.gb_edge_on.iloc[0]),
                       breakeven_at_carbon_endpoint_kg=float(at.d_carbon_kg.iloc[0]) if len(at) else np.nan,
                       carbon_endpoint_uses_cdn=int(dk["cdn"]),
                       breakeven_median_kwh_per_gb=float(cp.d_carbon_kg.median() / (cp.gb_edge_on.iloc[0] * gridu[scen])),
                       breakeven_at_endpoint_kwh_per_gb=float(at.d_carbon_kg.iloc[0] / (cp.gb_edge_on.iloc[0] * gridu[scen])) if len(at) else np.nan)
            cdn_rows.append(row)
            for kk, vv in row.items():
                if kk not in ("scenario", "avail"):
                    put(f"{base}.{kk}", vv)
            # omitted-footprint sensitivity
            xs = {"sens_0.20kg": 0.20, "breakeven_at_endpoint": row["breakeven_at_carbon_endpoint_kg"]}
            for nm, it in INTENS.items():
                xs[nm] = row["gb_edge_per_year"] * it * gridu[scen]
            for nm, x in xs.items():
                if not np.isfinite(x):
                    continue
                f2 = A1.add_cdn_footprint(d, "co2_LB_CCF", x)
                e2 = A1.endpoints(f2, "co2_LB_CCF")
                cdn_fp.append(dict(scenario=scen, avail=av, case=nm, added_kg_per_cdn_design=x, carbon_min_kg=e2["carbon_min_kg"],
                                   premium_eff_pct=e2["premium_eff_pct"], penalty_eff_pct=e2["penalty_eff_pct"],
                                   carbon_endpoint_design=e2["eff_carbon_endpoint_design"],
                                   carbon_endpoint_uses_cdn=int(e2["eff_carbon_endpoint_design"].split("|")[-1]),
                                   cost_endpoint_uses_cdn=int(e2["eff_cost_endpoint_design"].split("|")[-1])))
                for kk in ("added_kg_per_cdn_design", "carbon_min_kg", "premium_eff_pct", "penalty_eff_pct", "carbon_endpoint_uses_cdn"):
                    put(f"{base}.omitted.{nm}.{kk}", cdn_fp[-1][kk])
            if scen == "USE":
                pairs_all.append(cp.assign(scenario=scen, avail=av))
    _w(pd.DataFrame(cdn_rows), os.path.join(out, "cdn_pairs_summary.csv")); _w(pd.DataFrame(cdn_fp), os.path.join(out, "cdn_omitted_footprint.csv"))
    pd.concat(pairs_all).to_parquet(os.path.join(out, "cdn_pairs_USE150.parquet"), index=False)
    # reference-design CDN billing case
    for nm, des in A1.REF_DESIGNS.items():
        dd = {k: v for k, v in des.items() if k != "cdn"}
        row_off = A1.pick(full, "USE", **dd, cdn=0); row_on = A1.pick(full, "USE", **dd, cdn=1)
        put(f"S2.ref.{nm}.carbon_off_kg", row_off.co2_LB_CCF); put(f"S2.ref.{nm}.carbon_on_kg", row_on.co2_LB_CCF)
        put(f"S2.ref.{nm}.breakeven_kg", row_off.co2_LB_CCF - row_on.co2_LB_CCF)
        put(f"S2.ref.{nm}.cost_off_usd", row_off.cost_total); put(f"S2.ref.{nm}.cost_on_usd", row_on.cost_total)
        put(f"S2.ref.{nm}.cost_off_nofree_usd", row_off.cost_total_nofree); put(f"S2.ref.{nm}.cost_on_nofree_usd", row_on.cost_total_nofree)
        put(f"S2.ref.{nm}.d_cost_pct", 100 * (row_on.cost_total / row_off.cost_total - 1))
        put(f"S2.ref.{nm}.d_cost_nofree_pct", 100 * (row_on.cost_total_nofree / row_off.cost_total_nofree - 1))

    # ------------------------------------------------------------------ S3 operational vs embodied decomposition
    dec_rows = []
    for av in ("HA", "ANY"):
        d = A1.feasible(full, "USE", "150", av)
        for m in ["LB_CCF", "LB_BZ", "MB_AMZ"]:
            col = A1.ccol(m); e = A1.endpoints(d, col)
            pts = {"eff_cost_endpoint": e["eff_cost_endpoint_design"], "eff_carbon_endpoint": e["eff_carbon_endpoint_design"]}
            tie = d[d.cost_total <= e["cost_min_usd"] * (1 + 1e-9) + 1e-9].sort_values(col)
            pts["cost_tied_worst"] = A1._design_str(tie.iloc[-1])
            for nm, des in A1.REF_DESIGNS.items():
                pts[nm] = A1._design_str(pd.Series(des))
            for pn, ds_ in pts.items():
                vals = ds_.split("|"); q = dict(zip(A1.DEC, vals)); q["cdn"] = int(q["cdn"])
                r = A1.pick(full, "USE", **q)
                cs = A1.component_split(r, coef, m)
                tot = float(r[col])
                row = dict(avail=av, method=m, point=pn, design=ds_, total_kg=tot, operational_kg=float(r[A1.op_col(m)]),
                           embodied_kg=tot - float(r[A1.op_col(m)]), embodied_share=(tot - float(r[A1.op_col(m)])) / tot, **cs)
                dec_rows.append(row)
                for kk in ("total_kg", "operational_kg", "embodied_kg", "embodied_share"):
                    put(f"S3.USE.150.{av}.{m}.{pn}.{kk}", row[kk])
    _w(pd.DataFrame(dec_rows), os.path.join(out, "decomposition.csv"))
    # embodied share across the whole feasible space
    d = A1.feasible(full, "USE", "150", "ANY")
    es = d.emb_CCF / d.co2_LB_CCF
    put("S3.USE.150.ANY.LB_CCF.embodied_share_median", es.median()); put("S3.USE.150.ANY.LB_CCF.embodied_share_p05", es.quantile(.05))
    put("S3.USE.150.ANY.LB_CCF.embodied_share_p95", es.quantile(.95))
    if lever_mc is not None:
        for lev in ["graviton_web", "graviton_db", "amd_web", "burstable_web"]:
            g = lever_mc[lever_mc.lever == lev]
            for m in ["LB_CCF", "LB_BZ"]:
                put(f"S3.lever_mc.R1.{lev}.{m}.whole_life_median_pct", g[f"d_{m}_pct"].median())
                put(f"S3.lever_mc.R1.{lev}.{m}.operational_median_pct", g[f"d_{m}_op_pct"].median())
                put(f"S3.lever_mc.R1.{lev}.{m}.whole_life_p05_pct", g[f"d_{m}_pct"].quantile(.05))
                put(f"S3.lever_mc.R1.{lev}.{m}.whole_life_p95_pct", g[f"d_{m}_pct"].quantile(.95))
                put(f"S3.lever_mc.R1.{lev}.{m}.operational_p05_pct", g[f"d_{m}_op_pct"].quantile(.05))
                put(f"S3.lever_mc.R1.{lev}.{m}.operational_p95_pct", g[f"d_{m}_op_pct"].quantile(.95))

    # ------------------------------------------------------------------ S4 crossed Boavizta comparison
    cr = []
    for scen in USER_SCENARIOS:
        for th in A1.THRESHOLDS:
            for av in ("HA", "ANY"):
                d = A1.feasible(full, scen, th, av)
                for m in ["X_gBZ_eCCF", "X_gCCF_eBZ", "LB_BZ", "LB_CCF_op", "LB_BZ_op"]:
                    k = A1.kendall_detail(d.co2_LB_CCF.values, d[A1.ccol(m)].values)
                    cr.append(dict(scenario=scen, threshold_ms=th, avail=av, comparison=f"LB_CCF~{m}", n=len(d), tau_b=k["tau_b"],
                                   reversal_share_untied=k["discordant_share_untied"], reversal_share_all=k["discordant_share_all"]))
                k = A1.kendall_detail(d.op_LB_CCF.values, d.op_LB_BZ.values)
                cr.append(dict(scenario=scen, threshold_ms=th, avail=av, comparison="LB_CCF_op~LB_BZ_op", n=len(d), tau_b=k["tau_b"],
                               reversal_share_untied=k["discordant_share_untied"], reversal_share_all=k["discordant_share_all"]))
    cr = pd.DataFrame(cr); _w(cr, os.path.join(out, "crossed_boavizta.csv"))
    for r in cr.itertuples():
        put(f"S4.{r.scenario}.{r.threshold_ms}.{r.avail}.{r.comparison}.reversal_share_untied", r.reversal_share_untied)
        put(f"S4.{r.scenario}.{r.threshold_ms}.{r.avail}.{r.comparison}.tau_b", r.tau_b)

    # ------------------------------------------------------------------ S5 processor sensitivity surface
    sur = A1.processor_surface(coef); _w(sur, os.path.join(out, "processor_surface.csv"))
    be = []
    for vn, v in A1.PROC_VARIANTS.items():
        for pf in (0.85, 1.0, 1.2):
            for u in (0.1, 0.2, 0.3, 0.5, 0.8):
                g = A1.processor_breakeven(coef, v, u, pf)
                a = A1.per_vcpu_h("m6i", u, 0.365128, coef, v); b = A1.per_vcpu_h("m6g", u, 0.365128, coef, v, pf)
                be.append(dict(variant=vn, perf_graviton=pf, utilisation=u, breakeven_grid_kg_per_kwh=g,
                               graviton_minus_intel_pct_at_us_east_1=100 * (b / a - 1)))
    be = pd.DataFrame(be); _w(be, os.path.join(out, "processor_breakeven.csv"))
    for r in be.itertuples():
        put(f"S5.{r.variant}.perf{r.perf_graviton}.u{r.utilisation}.breakeven_grid", r.breakeven_grid_kg_per_kwh)
        put(f"S5.{r.variant}.perf{r.perf_graviton}.u{r.utilisation}.graviton_minus_intel_pct_us_east_1", r.graviton_minus_intel_pct_at_us_east_1)
    # design-level: Graviton web / db lever under each variant over all starting designs (USE/150/ANY)
    d = A1.feasible(full, "USE", "150", "ANY").copy()
    lv = []
    for vn, v in A1.PROC_VARIANTS.items():
        d["_v"] = A1.web_variant_carbon(d, coef, v)
        if vn == "V1_ccf_default":
            put("S5.check.V1_equals_primary_max_abs_kg", float((d["_v"] - d.co2_LB_CCF).abs().max()))
        for lev in [l for l in A1.lever_set() if l[0] in ("graviton_web", "graviton_db")]:
            n_app, si, ti = A1.lever_pairs(d, lev)
            dy = 100 * (d.loc[ti, "_v"].values / d.loc[si, "_v"].values - 1)
            lv.append(dict(variant=vn, lever=lev[0], n_pairs=len(si), share_carbon_down=float((dy < 0).mean()), median_pct=float(np.median(dy)),
                           p05_pct=float(np.percentile(dy, 5)), p95_pct=float(np.percentile(dy, 95))))
    lv = pd.DataFrame(lv); _w(lv, os.path.join(out, "processor_design_level.csv"))
    for r in lv.itertuples():
        put(f"S5.design_level.USE.150.ANY.{r.lever}.{r.variant}.share_carbon_down", r.share_carbon_down)
        put(f"S5.design_level.USE.150.ANY.{r.lever}.{r.variant}.median_pct", r.median_pct)

    # ------------------------------------------------------------------ S6 market-based limiting scenarios
    extra, meta = C.extra_grid_methods(coef)
    mbf = pd.DataFrame([dict(region=r, LB_CCF=coef["methods"]["LB_CCF"][r], MB_LIST=coef["methods"]["MB_LIST"][r],
                             MB_LIST_RES=extra["MB_LIST_RES"][r], MB_RES_ALL=extra["MB_RES_ALL"][r], MB_AMZ=0.0,
                             in_2021_list=r in C.MB_LIST_2021, residual_source=meta[r]) for r in REGIONS])
    _w(mbf, os.path.join(out, "market_based_factors.csv"))
    for r in mbf.itertuples():
        put(f"S6.factor.{r.region}.MB_RES_ALL", r.MB_RES_ALL); put(f"S6.factor.{r.region}.residual_source", r.residual_source)
    mb = []
    for scen in USER_SCENARIOS:
        for th in A1.THRESHOLDS:
            for av in ("HA", "ANY"):
                d = A1.feasible(full, scen, th, av)
                for m in ["LB_CCF", "MB_LIST", "MB_LIST_RES", "MB_RES_ALL", "MB_AMZ"]:
                    col = A1.ccol(m); e = A1.endpoints(d, col)
                    reg = d.groupby("region")[col].min().sort_values()
                    k = A1.kendall_detail(d.co2_LB_CCF.values, d[col].values) if m != "LB_CCF" else dict(tau_b=1.0, discordant_share_untied=0.0)
                    tied = d[d[col] <= e["carbon_min_kg"] * (1 + 1e-9) + 1e-9]
                    mb.append(dict(scenario=scen, threshold_ms=th, avail=av, method=m, n=len(d), carbon_min_kg=e["carbon_min_kg"],
                                   n_tied_minima=e["n_carbon_tied"], n_regions_tied=tied.region.nunique(),
                                   tied_regions=e["carbon_tied_regions"], tie_break_selected=e["eff_carbon_endpoint_design"],
                                   tie_break_cost_usd=e["eff_carbon_endpoint_cost_usd"],
                                   n_tied_at_min_cost=int((tied.cost_total <= tied.cost_total.min() * (1 + 1e-9) + 1e-9).sum()),
                                   tied_regions_at_min_cost=";".join(sorted(tied[tied.cost_total <= tied.cost_total.min() * (1 + 1e-9) + 1e-9].region.unique())),
                                   region_order=";".join(reg.index), tau_vs_LB_CCF=k["tau_b"], reversal_vs_LB_CCF=k["discordant_share_untied"],
                                   premium_eff_pct=e["premium_eff_pct"], penalty_eff_pct=e["penalty_eff_pct"]))
    mb = pd.DataFrame(mb); _w(mb, os.path.join(out, "market_based.csv"))
    for r in mb.itertuples():
        b = f"S6.{r.scenario}.{r.threshold_ms}.{r.avail}.{r.method}"
        for f in ("carbon_min_kg", "n_tied_minima", "n_regions_tied", "tied_regions", "tie_break_selected", "n_tied_at_min_cost",
                  "tied_regions_at_min_cost", "region_order", "tau_vs_LB_CCF", "reversal_vs_LB_CCF", "premium_eff_pct", "penalty_eff_pct"):
            put(f"{b}.{f}", getattr(r, f))

    # ------------------------------------------------------------------ S7 route inflation
    hr = []
    for infl in (1.5, 2.0, 2.5):
        hh, _ = A1.headline(full, ths=["150", "80"], spots=("incl",), methods=["LB_CCF", "LB_BZ", "MB_LIST_RES", "MB_RES_ALL"],
                            route_inflation=infl, tag=f"route_{infl}")
        hh["route_inflation"] = infl; hr.append(hh)
    hr = pd.concat(hr, ignore_index=True); _w(hr, os.path.join(out, "route_inflation.csv"))
    for r in hr.dropna(subset=["method"]).itertuples():
        b = f"S7.route{r.route_inflation}.{r.scenario}.{r.threshold_ms}.{r.avail}.{r.method}"
        for f in ("n_feasible", "feasible_regions", "carbon_min_kg", "eff_carbon_endpoint_region", "penalty_eff_pct",
                  "penalty_worst_cost_tied_pct", "premium_eff_pct", "tau_tau_b", "tau_discordant_share_untied"):
            put(f"{b}.{f}", getattr(r, f))
    for infl in (1.5, 2.0, 2.5):
        for s in USER_SCENARIOS:
            rt = A1.rtt_map(s, infl)
            for th in (150, 80):
                put(f"S7.route{infl}.{s}.{th}.latency_feasible_regions", ";".join(sorted(r for r, v in rt.items() if v <= th)))

    # ------------------------------------------------------------------ S8 lever robustness
    lever_map = {"region_eu-north-1": "region_cleanest_150ms_eu-north-1", "region_ca-central-1": "region_cleanest_80ms_ca-central-1"}
    mc_p = {}
    if lever_mc is not None:
        for lev, g in lever_mc.groupby("lever"):
            mc_p[lev] = dict(p_cost=float((g.d_cost_pct < 0).mean()),
                             **{f"p_{m}": float((g[f"d_{m}_pct"] < 0).mean()) for m in M.METHODS})

    def classify_all(lr):
        cls = []
        for r in lr.to_dict("records"):
            if r.get("n_pairs", 0) == 0:
                cls.append("not applicable"); continue
            c = A1.classify_lever(r)
            mk = lever_map.get(r["lever"], r["lever"])
            if c == "service-preserving co-benefit" and mk in mc_p:
                q = mc_p[mk]
                if not (q["p_cost"] >= 0.95 and all(q[f"p_{m}"] >= 0.95 for m in M.METHODS)):
                    c = "convention-dependent / contested"
            cls.append(c)
        lr["class"] = cls
        lr["mc_min_p_carbon_reduction_R1"] = [min(mc_p[lever_map.get(l, l)][f"p_{m}"] for m in M.METHODS) if lever_map.get(l, l) in mc_p else np.nan
                                                 for l in lr.lever]
        return lr

    LR = []
    sets = [("USE|150|ANY", A1.feasible(full, "USE", "150", "ANY")), ("USE|150|HA", A1.feasible(full, "USE", "150", "HA")),
            ("WEU|150|ANY", A1.feasible(full, "WEU", "150", "ANY")), ("AU|150|ANY", A1.feasible(full, "AU", "150", "ANY")),
            ("AU|150|HA|region_fixed_ap-southeast-2", A1.feasible(full, "AU", "150", "HA", region_fixed="ap-southeast-2")),
            ("USE|150|ANY|spot_excl", A1.feasible(full, "USE", "150", "ANY", "excl"))]
    for tag, f in sets:
        lr = classify_all(A1.lever_robustness(f, tag=tag)); LR.append(lr)
    LR = pd.concat(LR, ignore_index=True); _w(LR, os.path.join(out, "lever_robustness.csv"))
    for r in LR.to_dict("records"):
        b = f"S8.{r['tag']}.{r['lever']}"
        for f in ["n_applicable", "n_pairs", "share_cost_down", "share_cost_up", "share_cost_unchanged", "cost_median_pct", "class",
                  "mc_min_p_carbon_reduction_R1"] + \
                 [f"{x}_{m}" for x in ("share_carbon_down", "share_carbon_up", "share_both_down", "carbon_median_pct", "op_contrib_median_pp", "emb_contrib_median_pp", "op_change_median_pct")
                  for m in A1.LEVER_METHODS]:
            if f in r:
                put(f"{b}.{f}", r[f])
    nm_rows = []
    for nm, des in A1.REF_DESIGNS.items():
        nl = A1.named_lever_effects(full, des, tag=nm); nm_rows.append(nl)
    au_ref = dict(A1.REF_DESIGNS["R1_illustrative_reference"], region="ap-southeast-2")
    nm_rows.append(A1.named_lever_effects(full, au_ref, scen="AU", th="150", avail="ANY", tag="AU_R1_sydney"))
    nm = pd.concat(nm_rows, ignore_index=True); _w(nm, os.path.join(out, "lever_named.csv"))
    for r in nm.to_dict("records"):
        if r.get("target_feasible"):
            b = f"S8.named.{r['tag']}.{r['lever']}"
            put(f"{b}.d_cost_pct", r["d_cost_pct"])
            for m in A1.LEVER_METHODS:
                put(f"{b}.d_carbon_pct_{m}", r[f"d_carbon_pct_{m}"])
            put(f"{b}.d_op_pp_LB_CCF", r["d_op_pp_LB_CCF"]); put(f"{b}.d_emb_pp_LB_CCF", r["d_emb_pp_LB_CCF"])
    for nmk, des in A1.REF_DESIGNS.items():
        r = A1.pick(full, "USE", **des)
        put(f"S8.named.{nmk}.cost_usd", r.cost_total); put(f"S8.named.{nmk}.carbon_LB_CCF_kg", r.co2_LB_CCF)
        put(f"S8.named.{nmk}.feasible_USE_150", bool(r.available and r.cap_feasible and r.lat_ok_150))

    # ------------------------------------------------------------------ S9 alternative workload profiles
    base_prof = aux["prof"]
    put("S9.base.peak_to_mean", float(base_prof["s"].max() / base_prof["s"].mean()))
    wp_h, wp_l = [], []
    import prices
    dfp, attrs = prices.load_prices(); pr = prices.price_lookup(dfp)
    for lab, target in (("flatter_pmr2", 2.0), ("peakier_pmr10", 10.0)):
        g = gamma_for_pmr(target, p)
        q = dict(p, profile_gamma=g)
        prof = M.demand_profile(q)
        dfw, auxw = M.evaluate(q, pr, attrs, prof=prof)
        dfw = A1.add_extra_carbon(dfw, auxw["coef"])
        put(f"S9.{lab}.gamma", g); put(f"S9.{lab}.peak_to_mean", float(prof["s"].max() / prof["s"].mean()))
        put(f"S9.{lab}.annual_page_views", float(auxw["pv_month"].sum())); put(f"S9.{lab}.peak_page_views_per_s", float(p["pv_peak"] * prof["s"].max()))
        hh, _ = A1.headline(dfw, ths=["150", "none"], spots=("incl",), methods=["LB_CCF", "LB_BZ", "MB_LIST_RES", "MB_RES_ALL"], tag=lab)
        wp_h.append(hh)
        for r in hh.dropna(subset=["method"]).itertuples():
            b = f"S9.{lab}.{r.scenario}.{r.threshold_ms}.{r.avail}.{r.method}"
            for f in ("n_feasible", "carbon_min_kg", "cost_min_usd", "eff_carbon_endpoint_region", "penalty_eff_pct", "penalty_worst_cost_tied_pct",
                      "premium_eff_pct", "tau_tau_b", "tau_discordant_share_untied", "eff_carbon_endpoint_design", "eff_cost_endpoint_design"):
                put(f"{b}.{f}", getattr(r, f))
        lr = classify_all(A1.lever_robustness(A1.feasible(dfw, "USE", "150", "ANY"), tag=f"{lab}|USE|150|ANY")); wp_l.append(lr)
        for r in lr.to_dict("records"):
            b = f"S9.{lab}.levers.{r['lever']}"
            for f in ("n_pairs", "share_cost_down", "cost_median_pct", "share_carbon_down_LB_CCF", "carbon_median_pct_LB_CCF", "class"):
                if f in r:
                    put(f"{b}.{f}", r[f])
        del dfw
    _w(pd.concat(wp_h, ignore_index=True), os.path.join(out, "workload_profiles_headline.csv"))
    _w(pd.concat(wp_l, ignore_index=True), os.path.join(out, "workload_profiles_levers.csv"))

    # ------------------------------------------------------------------ S10 joint coefficient uncertainty (headline)
    mc = run_headline_mc(root, mc_draws, mc_shards, reuse_mc)
    mc.to_parquet(os.path.join(out, "mc_headline_draws.parquet"), index=False)
    put("S10.draws", int(mc.draw.nunique()))
    ms = []
    cen = h[(h.threshold_ms == "150") & (h.spot == "incl")].set_index(["scenario", "avail", "method"])
    for (scen, av, m), g in mc.dropna(subset=["method"]).groupby(["scenario", "avail", "method"]):
        c = cen.loc[(scen, av, m)]
        row = dict(scenario=scen, avail=av, method=m, draws=len(g),
                   central_carbon_min_region=c.eff_carbon_endpoint_region,
                   share_carbon_min_region_equals_central=float((g.eff_carbon_endpoint_region == c.eff_carbon_endpoint_region).mean()),
                   carbon_min_region_modal=g.eff_carbon_endpoint_region.mode().iloc[0],
                   carbon_min_region_counts=";".join(f"{k}:{v}" for k, v in g.eff_carbon_endpoint_region.value_counts().items()),
                   share_carbon_endpoint_design_equals_central=float((g.eff_carbon_endpoint_design == c.eff_carbon_endpoint_design).mean()),
                   share_cost_endpoint_design_equals_central=float((g.eff_cost_endpoint_design == c.eff_cost_endpoint_design).mean()),
                   share_draws_with_cost_ties=float((g.n_cost_tied > 1).mean()))
        for f in ("carbon_min_kg", "eff_cost_endpoint_carbon_kg", "penalty_eff_pct", "penalty_worst_cost_tied_pct", "premium_eff_pct",
                  "tau_b", "discordant_share_untied", "region_share_cost", "region_share_carbon_LB_CCF", "cost_min_usd", "n_feasible"):
            if f in g and g[f].notna().any():
                cf = {"tau_b": "tau_tau_b", "discordant_share_untied": "tau_discordant_share_untied"}.get(f, f)
                row[f"{f}_central"] = float(c[cf]) if cf in c.index and pd.notna(c[cf]) else np.nan
                row[f"{f}_median"] = float(g[f].median()); row[f"{f}_p05"] = float(g[f].quantile(.05)); row[f"{f}_p95"] = float(g[f].quantile(.95))
        ms.append(row)
    ms = pd.DataFrame(ms); _w(ms, os.path.join(out, "mc_headline_summary.csv"))
    for r in ms.to_dict("records"):
        b = f"S10.{r['scenario']}.150.{r['avail']}.{r['method']}"
        for k_, v_ in r.items():
            if k_ not in ("scenario", "avail", "method"):
                put(f"{b}.{k_}", v_)

    # central region main-effect shares for comparison with MC
    for scen in USER_SCENARIOS:
        for av in ("HA", "ANY"):
            d = A1.feasible(full, scen, "150", av)
            put(f"S10.central.{scen}.150.{av}.region_share_cost", A1.main_effect_share(d, "cost_total", "region"))
            put(f"S10.central.{scen}.150.{av}.region_share_carbon_LB_CCF", A1.main_effect_share(d, "co2_LB_CCF", "region"))

    return full, h, fr, LR
