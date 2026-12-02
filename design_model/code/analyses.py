"""Design-space analyses: symmetric lexicographic endpoints, service classes, CDN boundary, operational vs
embodied decomposition, crossed Boavizta comparison, processor allocation surface, residual-mix market-based variants,
route-inflation and workload-shape sensitivity, subgroup alignment, lever robustness over all starting designs.
All functions are pure: they take the design-space DataFrame produced by model.evaluate and return DataFrames/dicts."""
import numpy as np
import pandas as pd
from scipy.stats import kendalltau
from config import REGIONS, USER_SCENARIOS
import model as M
import carbon as C

KEYS = ["scenario", "region", "web", "policy", "purchase", "db", "az", "s3", "cdn"]
DEC = ["region", "web", "policy", "purchase", "db", "az", "s3", "cdn"]
THRESHOLDS = ["none", "150", "80"]
AVAIL = {"HA": "Multi-AZ database required (primary)", "ANY": "availability unconstrained (secondary)"}
# carbon outcome columns (whole-life = operational + allocated embodied unless suffixed _op)
METHOD_LABELS = {
    "LB_CCF": "Location-based, CCF grid factors + CCF embodied (primary)",
    "LB_BZ": "Location-based, Boavizta grid factors + Boavizta embodied",
    "LB_G25": "Location-based, Google 2025 grid data + CCF embodied",
    "MB_LIST": "Market-based limiting scenario: 2021 >95%-renewable list = 0, others location-based",
    "MB_LIST_RES": "Market-based limiting scenario: 2021 list = 0, others residual mix",
    "MB_RES_ALL": "Market-based limiting scenario: no instruments, residual mix everywhere",
    "MB_AMZ": "Market-based limiting scenario: all regions fully matched (operational = 0)",
    "X_gBZ_eCCF": "Crossed: Boavizta grid factors + CCF embodied",
    "X_gCCF_eBZ": "Crossed: CCF grid factors + Boavizta embodied",
    "LB_CCF_op": "Operational only, CCF grid factors", "LB_BZ_op": "Operational only, Boavizta grid factors",
    "LB_G25_op": "Operational only, Google 2025 grid", "MB_LIST_op": "Operational only, MB 2021 list",
}
HEADLINE_METHODS = ["LB_CCF", "LB_BZ", "LB_G25", "MB_LIST", "MB_LIST_RES", "MB_RES_ALL", "MB_AMZ", "LB_CCF_op", "LB_BZ_op"]
REF_DESIGNS = {  # illustrative reference designs (decisions only; scenario USE unless stated)
    "R1_illustrative_reference": dict(region="us-east-1", web="m6i.large", policy="static", purchase="od",
                                      db="db.m6i.xlarge", az="Multi-AZ", s3="std", cdn=0),
    "R2_autoscaled_HA": dict(region="us-east-1", web="m6i.large", policy="tt60", purchase="od",
                             db="db.m6i.large", az="Multi-AZ", s3="std", cdn=0),
    "R3_committed_large_web": dict(region="us-east-1", web="m6i.xlarge", policy="static", purchase="commit1y",
                                   db="db.m6i.xlarge", az="Multi-AZ", s3="std", cdn=1),
    "R4_europe_hosted": dict(region="eu-west-1", web="m6i.xlarge", policy="static", purchase="od",
                             db="db.m6i.xlarge", az="Multi-AZ", s3="std", cdn=0),
}
EPS = 1e-9


# ------------------------------------------------------------------------------------------------ carbon columns
def add_extra_carbon(df, coef):
    """Add residual-mix market-based variants and crossed grid x embodied columns (kg/yr). Uses df['kwh_total']
    (already PUE-scaled) so it is consistent with perturbed draws."""
    extra, _ = C.extra_grid_methods(coef)
    for m, ef in extra.items():
        df[f"op_{m}"] = df["kwh_total"] * df["region"].map(ef)
        df[f"co2_{m}"] = df[f"op_{m}"] + df["emb_CCF"]
    df["co2_X_gBZ_eCCF"] = df["op_LB_BZ"] + df["emb_CCF"]
    df["co2_X_gCCF_eBZ"] = df["op_LB_CCF"] + df["emb_BZ"]
    return df


def ccol(m):
    if m.endswith("_op"):
        return "op_" + m[:-3]
    return "co2_" + m


def emb_col(m):
    return "emb_BZ" if m in ("LB_BZ", "X_gCCF_eBZ") else ("zero" if m.endswith("_op") else "emb_CCF")


def op_col(m):
    if m.endswith("_op"):
        return "op_" + m[:-3]
    return {"X_gBZ_eCCF": "op_LB_BZ", "X_gCCF_eBZ": "op_LB_CCF"}.get(m, "op_" + m)


# ------------------------------------------------------------------------------------------------ feasibility
def rtt_map(scen, route_inflation):
    q = dict(M.PARAMS, route_inflation=route_inflation)
    return {r: M.rtt_ms(scen, r, q)[0] for r in REGIONS}


def feasible(df, scen, th="150", avail="ANY", spot="incl", route_inflation=None, region_fixed=None):
    m = (df.scenario == scen) & df.available & df.cap_feasible
    if th != "none":
        if route_inflation is None:
            m &= df[f"lat_ok_{th}"]
        else:
            rt = rtt_map(scen, route_inflation)
            m &= df.region.map(rt) <= float(th)
    if avail == "HA":
        m &= df.ha_ok
    if spot == "excl":
        m &= ~df.spot_peak_risk
    if region_fixed is not None:
        m &= df.region == region_fixed
    return df[m]


# ------------------------------------------------------------------------------------------------ rank statistics
def _tie_pairs(*cols):
    v = pd.DataFrame({i: c for i, c in enumerate(cols)}).value_counts().values.astype(float)
    return float((v * (v - 1) / 2).sum())


def kendall_detail(x, y):
    """Kendall tau_b with explicit pair denominators (values rounded to 1e-6 before tie detection)."""
    x = np.round(np.asarray(x, float), 6); y = np.round(np.asarray(y, float), 6)
    n = len(x); n0 = n * (n - 1) / 2
    n1, n2, n3 = _tie_pairs(x), _tie_pairs(y), _tie_pairs(x, y)
    untied = n0 - n1 - n2 + n3
    tau = kendalltau(x, y).statistic if n > 1 else float("nan")
    if not np.isfinite(tau):
        return dict(n=n, pairs_all=n0, tau_b=float("nan"))
    s = tau * np.sqrt((n0 - n1) * (n0 - n2))           # C - D
    Cn, Dn = (untied + s) / 2, (untied - s) / 2
    return dict(n=n, pairs_all=n0, pairs_tied_x=n1, pairs_tied_y=n2, pairs_tied_both=n3, pairs_untied=untied,
                concordant=Cn, discordant=Dn, tau_b=float(tau), tau_a=float(s / n0),
                discordant_share_all=float(Dn / n0), discordant_share_untied=float(Dn / untied) if untied else float("nan"),
                tied_x_share=float(n1 / n0), tied_y_share=float(n2 / n0))


# ------------------------------------------------------------------------------------------------ endpoints & frontier
def _design_str(r):
    return "|".join(str(r[k]) for k in DEC)


def endpoints(d, col, cost="cost_total"):
    """Symmetric lexicographic endpoints.
    cost-efficient endpoint  = argmin cost, ties broken by min carbon (then decision string);
    carbon-efficient endpoint = argmin carbon, ties broken by min cost (then decision string).
    Also returns the full cost-tied set (penalty range)."""
    c = d[cost].values; y = d[col].values
    cmin = c.min(); ymin = y.min()
    tie_c = d[c <= cmin * (1 + EPS) + EPS]
    tie_y = d[y <= ymin * (1 + EPS) + EPS]
    ec = tie_c.sort_values([col] + DEC, kind="mergesort").iloc[0]
    ek = tie_y.sort_values([cost] + DEC, kind="mergesort").iloc[0]
    ec = ec.copy(); ek = ek.copy(); ec["_s"] = _design_str(ec); ek["_s"] = _design_str(ek)
    worst_c = tie_c[col].max()
    pen = lambda v: 100 * (v / ymin - 1) if ymin > 0 else float("nan")
    return dict(cost_min_usd=float(cmin), carbon_min_kg=float(ymin),
                n_cost_tied=int(len(tie_c)), n_carbon_tied=int(len(tie_y)),
                cost_tied_regions=";".join(sorted(tie_c.region.unique())), carbon_tied_regions=";".join(sorted(tie_y.region.unique())),
                eff_cost_endpoint_design=ec["_s"], eff_cost_endpoint_carbon_kg=float(ec[col]), eff_cost_endpoint_region=ec["region"],
                eff_carbon_endpoint_design=ek["_s"], eff_carbon_endpoint_cost_usd=float(ek[cost]), eff_carbon_endpoint_region=ek["region"],
                cost_tied_carbon_max_kg=float(worst_c),
                penalty_eff_pct=pen(ec[col]), penalty_worst_cost_tied_pct=pen(worst_c),
                premium_eff_pct=float(100 * (ek[cost] / cmin - 1)),
                premium_max_carbon_tied_pct=float(100 * (tie_y[cost].max() / cmin - 1)))


def pareto(d, col, cost="cost_total"):
    """Pareto front (min cost, min carbon). Points with identical (cost, carbon) are merged; multiplicity is reported."""
    g = d.assign(_c=np.round(d[cost], 6), _y=np.round(d[col], 6)).sort_values(["_c", "_y"] + DEC, kind="mergesort")
    best = np.inf; keep = []
    for idx, yv in zip(g.index, g["_y"].values):
        if yv < best - 1e-9:
            keep.append(idx); best = yv
    f = g.loc[keep].copy()
    mult = g.groupby(["_c", "_y"]).size()
    f["n_designs_at_point"] = [int(mult.loc[(a, b)]) for a, b in zip(f["_c"], f["_y"])]
    c0, y0 = f[cost].iloc[0], f[col].iloc[0]
    ymin = f[col].iloc[-1]
    f["premium_vs_eff_cost_endpoint_pct"] = 100 * (f[cost] / c0 - 1)
    f["reduction_vs_eff_cost_endpoint_pct"] = 100 * (1 - f[col] / y0)
    f["share_of_achievable_reduction"] = (y0 - f[col]) / (y0 - ymin) if y0 > ymin else 0.0
    dc, dy = f[cost].diff(), -f[col].diff()
    f["marginal_usd_per_kg"] = dc / dy
    return f.drop(columns=["_c", "_y"])


def region_swap(d, col, cost="cost_total"):
    """For every feasible design: the lowest-carbon region swap (other decisions fixed) that costs no more
    (<= own cost) and, separately, exactly the same (zero price premium)."""
    g = d[DEC + [cost, col]].copy()
    g["_k"] = g[["web", "policy", "purchase", "db", "az", "s3", "cdn"]].astype(str).agg("|".join, axis=1)
    out_le, out_eq = np.empty(len(g)), np.empty(len(g))
    for _, idx in g.groupby("_k").indices.items():
        cc = g[cost].values[idx]; yy = g[col].values[idx]
        le = cc[None, :] <= cc[:, None] * (1 + EPS) + EPS
        eq = np.abs(cc[None, :] - cc[:, None]) <= cc[:, None] * EPS + EPS
        out_le[idx] = np.where(le, yy[None, :], np.inf).min(axis=1)
        out_eq[idx] = np.where(eq, yy[None, :], np.inf).min(axis=1)
    y = g[col].values
    red_le = 1 - out_le / y; red_eq = 1 - out_eq / y
    return dict(n=len(g), share_any_le=float((red_le > 1e-6).mean()), median_red_le_pct=float(100 * np.median(red_le[red_le > 1e-6])) if (red_le > 1e-6).any() else 0.0,
                share_any_eq=float((red_eq > 1e-6).mean()), median_red_eq_pct=float(100 * np.median(red_eq[red_eq > 1e-6])) if (red_eq > 1e-6).any() else 0.0,
                max_red_eq_pct=float(100 * red_eq.max()))


def main_effect_share(d, ycol, dec):
    y = np.log(d[ycol].values)
    grand = y.mean(); sst = ((y - grand) ** 2).sum()
    g = pd.Series(y).groupby(d[dec].values)
    return float((g.size() * (g.mean() - grand) ** 2).sum() / sst) if sst > 0 else float("nan")


# ------------------------------------------------------------------------------------------------ headline grid
def headline(df, scens=None, ths=THRESHOLDS, avails=("HA", "ANY"), spots=("incl", "excl"), methods=HEADLINE_METHODS,
             route_inflation=None, tag="central", with_tau=True):
    rows, fronts = [], []
    for scen in scens or sorted(USER_SCENARIOS):
        for th in ths:
            for av in avails:
                for sp in spots:
                    d = feasible(df, scen, th, av, sp, route_inflation=route_inflation)
                    if len(d) == 0:
                        rows.append(dict(tag=tag, scenario=scen, threshold_ms=th, avail=av, spot=sp, n_feasible=0)); continue
                    for m in methods:
                        col = ccol(m)
                        if (d[col] <= 0).all():
                            continue
                        e = endpoints(d, col)
                        k = kendall_detail(d.cost_total.values, d[col].values) if with_tau else {}
                        f = pareto(d, col)
                        row = dict(tag=tag, scenario=scen, threshold_ms=th, avail=av, spot=sp, method=m, n_feasible=len(d),
                                   feasible_regions=";".join(sorted(d.region.unique())), pareto_size=len(f), **e,
                                   **{f"tau_{a}": b for a, b in k.items()})
                        ek = f.iloc[-1]
                        row["eff_carbon_endpoint_op_share"] = float(ek[op_col(m)] / ek[col]) if emb_col(m) != "zero" else 1.0
                        rows.append(row)
                        if sp == "incl":
                            fronts.append(f.assign(tag=tag, threshold_ms=th, avail=av, method=m)[
                                ["tag", "scenario", "threshold_ms", "avail", "method"] + DEC +
                                ["cost_total", col, "n_designs_at_point", "premium_vs_eff_cost_endpoint_pct",
                                 "reduction_vs_eff_cost_endpoint_pct", "share_of_achievable_reduction", "marginal_usd_per_kg"]
                            ].rename(columns={col: "carbon_kg"}))
    return pd.DataFrame(rows), (pd.concat(fronts, ignore_index=True) if fronts else pd.DataFrame())


# ------------------------------------------------------------------------------------------------ decomposition
def decompose_row(r, m):
    tot = r[ccol(m)]; op = r[op_col(m)]; em = 0.0 if emb_col(m) == "zero" else r[emb_col(m)]
    pue = None
    return dict(total_kg=float(tot), operational_kg=float(op), embodied_kg=float(em),
                embodied_share=float(em / tot) if tot > 0 else float("nan"))


def component_split(r, coef, m="LB_CCF"):
    """Operational by tier (web / db compute / db storage / S3) and embodied by tier for one design row."""
    pue = coef["ccf"]["pue"]
    allg = dict(coef["methods"]); allg.update(C.extra_grid_methods(coef)[0])
    gm = {"X_gBZ_eCCF": "LB_BZ", "X_gCCF_eBZ": "LB_CCF"}.get(m, m.replace("_op", ""))
    ef = allg[gm][r["region"]]
    es = "bz" if emb_col(m) == "emb_BZ" else "ccf"
    out = dict(op_web=r["kwh_web"] * pue * ef, op_db=r["kwh_db"] * pue * ef, op_db_storage=r["kwh_db_storage"] * pue * ef,
               op_s3=r["kwh_s3"] * pue * ef)
    if emb_col(m) != "zero":
        out.update(emb_web=r[f"emb_{es}_web"], emb_db=r[f"emb_{es}_db"])
    else:
        out.update(emb_web=0.0, emb_db=0.0)
    return {k: float(v) for k, v in out.items()}


# ------------------------------------------------------------------------------------------------ levers
def lever_set():
    """(name, decision, applicability(start row frame) -> mask, change dict or callable)."""
    same_size = lambda fam: (lambda s: s["web"].str.replace(r"^[a-z0-9]+\.", fam + ".", regex=True))
    L = [
        ("graviton_web", "D2", lambda s: s.web.str.startswith("m6i."), {"web": same_size("m6g")}),
        ("amd_web", "D2", lambda s: s.web.str.startswith("m6i."), {"web": same_size("m6a")}),
        ("burstable_web", "D2", lambda s: s.web.str.startswith("m6i."), {"web": same_size("t3")}),
        ("autoscale_tt40", "D3", lambda s: s.policy == "static", {"policy": "tt40"}),
        ("autoscale_tt60", "D3", lambda s: s.policy == "static", {"policy": "tt60"}),
        ("autoscale_tt75", "D3", lambda s: s.policy == "static", {"policy": "tt75"}),
        ("scheduled_scaling", "D3", lambda s: s.policy == "static", {"policy": "sched"}),
        ("savings_plan_1y", "D4", lambda s: s.purchase == "od", {"purchase": "commit1y"}),
        ("spot_above_floor", "D4", lambda s: s.purchase == "od", {"purchase": "spot"}),
        ("graviton_db", "D5", lambda s: s.db.str.startswith("db.m6i."), {"db": lambda s: s.db.str.replace("db.m6i.", "db.m6g.", regex=False)}),
        ("rightsize_db", "D5", lambda s: s.db.str.endswith(".xlarge"), {"db": lambda s: s.db.str.replace(".xlarge", ".large", regex=False)}),
        ("single_az_db", "D5", lambda s: s.az == "Multi-AZ", {"az": "Single-AZ"}),
        ("s3_ia_lifecycle", "D6", lambda s: s.s3 == "std", {"s3": "ia_lifecycle"}),
        ("s3_intelligent_tiering", "D6", lambda s: s.s3 == "std", {"s3": "intelligent"}),
        ("cdn_on", "D7", lambda s: s.cdn == 0, {"cdn": 1}),
        ("region_eu-north-1", "D1", lambda s: s.region != "eu-north-1", {"region": "eu-north-1"}),
        ("region_ca-central-1", "D1", lambda s: s.region != "ca-central-1", {"region": "ca-central-1"}),
        ("region_us-west-2", "D1", lambda s: s.region != "us-west-2", {"region": "us-west-2"}),
    ]
    return L


LEVER_LABELS = {"graviton_web": "Graviton web tier (m6i to m6g)", "amd_web": "AMD web tier (m6i to m6a)",
                "burstable_web": "Burstable web tier (m6i to t3)", "autoscale_tt40": "Target tracking 40%",
                "autoscale_tt60": "Target tracking 60%", "autoscale_tt75": "Target tracking 75%",
                "scheduled_scaling": "Scheduled scaling", "savings_plan_1y": "1-yr savings plan + RDS RI",
                "spot_above_floor": "Spot above 2-instance floor", "graviton_db": "Graviton database (db.m6g)",
                "rightsize_db": "Right-size database (xlarge to large)", "single_az_db": "Single-AZ database",
                "s3_ia_lifecycle": "S3 Standard-IA lifecycle", "s3_intelligent_tiering": "S3 Intelligent-Tiering",
                "cdn_on": "CloudFront on", "region_eu-north-1": "Relocate to eu-north-1",
                "region_ca-central-1": "Relocate to ca-central-1", "region_us-west-2": "Relocate to us-west-2"}
LEVER_METHODS = ["LB_CCF", "LB_BZ", "LB_G25", "MB_LIST", "MB_LIST_RES", "MB_RES_ALL", "MB_AMZ"]


def lever_pairs(feas, lever):
    """Matched (start, target) pairs within one feasible set for one lever."""
    name, dec, app, chg = lever
    s = feas[app(feas)]
    t = s[KEYS].copy()
    for k, v in chg.items():
        t[k] = v(s) if callable(v) else v
    t = t.reset_index().rename(columns={"index": "start_idx"})
    idx = feas.reset_index().rename(columns={"index": "target_idx"})[KEYS + ["target_idx"]]
    mm = t.merge(idx, on=KEYS, how="left")
    n_app = len(mm)
    mm = mm.dropna(subset=["target_idx"])
    return n_app, mm.start_idx.values, mm.target_idx.values.astype(int)


def lever_robustness(feas, levers=None, methods=LEVER_METHODS, tag=""):
    rows, pairs_out = [], []
    for lev in levers or lever_set():
        n_app, si, ti = lever_pairs(feas, lev)
        if len(si) == 0:
            rows.append(dict(tag=tag, lever=lev[0], decision=lev[1], n_applicable=n_app, n_pairs=0)); continue
        S, T = feas.loc[si], feas.loc[ti]
        dc = 100 * (T.cost_total.values / S.cost_total.values - 1)
        row = dict(tag=tag, lever=lev[0], decision=lev[1], label=LEVER_LABELS[lev[0]], n_applicable=n_app, n_pairs=len(si),
                   share_cost_down=float((dc < -1e-9).mean()), share_cost_up=float((dc > 1e-9).mean()),
                   share_cost_unchanged=float((np.abs(dc) <= 1e-9).mean()), cost_median_pct=float(np.median(dc)),
                   cost_p05_pct=float(np.percentile(dc, 5)), cost_p95_pct=float(np.percentile(dc, 95)))
        dco = {}
        for m in methods:
            y0, y1 = S[ccol(m)].values, T[ccol(m)].values
            dy = 100 * (y1 / y0 - 1); dco[m] = dy
            o0, o1 = S[op_col(m)].values, T[op_col(m)].values
            e0 = S[emb_col(m)].values; e1 = T[emb_col(m)].values
            row[f"share_carbon_down_{m}"] = float((dy < -1e-9).mean())
            row[f"share_carbon_up_{m}"] = float((dy > 1e-9).mean())
            row[f"share_both_down_{m}"] = float(((dy < -1e-9) & (dc < -1e-9)).mean())
            row[f"carbon_median_pct_{m}"] = float(np.median(dy))
            row[f"carbon_p05_pct_{m}"] = float(np.percentile(dy, 5)); row[f"carbon_p95_pct_{m}"] = float(np.percentile(dy, 95))
            row[f"max_abs_carbon_change_pct_{m}"] = float(np.abs(dy).max())
            row[f"op_contrib_median_pp_{m}"] = float(np.median(100 * (o1 - o0) / y0))
            row[f"emb_contrib_median_pp_{m}"] = float(np.median(100 * (e1 - e0) / y0))
            with np.errstate(divide="ignore", invalid="ignore"):
                opc = 100 * (o1 / o0 - 1)
            row[f"op_change_median_pct_{m}"] = float(np.nanmedian(opc)) if np.isfinite(opc).any() else float("nan")
        rows.append(row)
    return pd.DataFrame(rows)


def classify_lever(r, methods=LEVER_METHODS, thr=0.95, negl=1.0):
    """Lever classes (documented rules, applied in this order). 'Adverse' means a strict increase; starting designs in
    which the lever changes nothing (e.g. a scaling policy at the 2-instance floor) are not adverse."""
    if r["lever"] == "single_az_db":
        return "availability-degrading trade-off"
    if all(r[f"max_abs_carbon_change_pct_{m}"] < 1e-9 for m in methods):
        return "cost-only by model construction"
    if r["decision"] == "D7":
        return "boundary-dependent small effect"
    if all(abs(r[f"carbon_median_pct_{m}"]) < negl for m in methods):
        return "negligible in this scenario"
    if (r["share_cost_up"] <= 1 - thr and r["cost_median_pct"] < 0
            and all(r[f"share_carbon_up_{m}"] <= 1 - thr and r[f"carbon_median_pct_{m}"] < 0 for m in methods)):
        return "service-preserving co-benefit"
    return "convention-dependent / contested"


def pick(df, scen="USE", **dec):
    m = (df.scenario == scen).values
    for k, v in dec.items():
        m &= (df[k] == v).values
    r = df[m]
    assert len(r) == 1, (dec, len(r))
    return r.iloc[0]


def named_lever_effects(df, design, scen="USE", th="150", avail="ANY", methods=LEVER_METHODS, tag=""):
    feas = feasible(df, scen, th, avail)
    s = feas
    for k, v in design.items():
        s = s[s[k] == v]
    assert len(s) == 1, (design, len(s))
    rows = []
    for lev in lever_set():
        n_app, si, ti = lever_pairs(s, lev)
        if n_app == 0:
            rows.append(dict(tag=tag, lever=lev[0], applicable=False)); continue
        # target looked up in the full feasible set
        name, dec, app, chg = lev
        t = s[KEYS].copy()
        for k, v in chg.items():
            t[k] = v(s) if callable(v) else v
        hit = feas.reset_index().merge(t, on=KEYS)
        if len(hit) == 0:
            rows.append(dict(tag=tag, lever=lev[0], applicable=True, target_feasible=False)); continue
        S, T = s.iloc[0], hit.iloc[0]
        row = dict(tag=tag, lever=lev[0], label=LEVER_LABELS[lev[0]], applicable=True, target_feasible=True,
                   d_cost_pct=float(100 * (T.cost_total / S.cost_total - 1)), d_cost_usd=float(T.cost_total - S.cost_total))
        for m in methods:
            row[f"d_carbon_pct_{m}"] = float(100 * (T[ccol(m)] / S[ccol(m)] - 1))
            row[f"d_op_pp_{m}"] = float(100 * (T[op_col(m)] - S[op_col(m)]) / S[ccol(m)])
            row[f"d_emb_pp_{m}"] = float(100 * (T[emb_col(m)] - S[emb_col(m)]) / S[ccol(m)])
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ CDN boundary
def cdn_pairs(feas, col="co2_LB_CCF"):
    on = feas[feas.cdn == 1]; off = feas[feas.cdn == 0]
    k = [c for c in KEYS if c != "cdn"]
    mm = off[k + [col, "cost_total", "cost_total_nofree", "op_LB_CCF", "emb_CCF", "gb_edge"]].merge(
        on[k + [col, "cost_total", "cost_total_nofree", "op_LB_CCF", "emb_CCF", "gb_edge"]], on=k, suffixes=("_off", "_on"))
    mm["d_carbon_kg"] = mm[f"{col}_off"] - mm[f"{col}_on"]          # >0: CDN lowers modelled carbon
    mm["d_carbon_pct"] = 100 * (mm[f"{col}_on"] / mm[f"{col}_off"] - 1)
    mm["d_cost_pct"] = 100 * (mm.cost_total_on / mm.cost_total_off - 1)
    mm["d_cost_nofree_pct"] = 100 * (mm.cost_total_nofree_on / mm.cost_total_nofree_off - 1)
    mm["breakeven_kg"] = mm["d_carbon_kg"]
    return mm


def add_cdn_footprint(feas, col, x_kg):
    f = feas.copy()
    f[col] = f[col] + x_kg * (f.cdn == 1)
    return f


# ------------------------------------------------------------------------------------------------ processor surface
_CACHE = {}


def _mem_extra(it, coef):
    k = ("mem", it)
    if k not in _CACHE:
        _CACHE[k] = C.memory_extra_gb(it, coef["ccf"])
    return _CACHE[k]


def _te(fam):
    k = ("te", fam)
    if k not in _CACHE:
        _CACHE[k] = C.ccf_embodied_total(fam)[0]
    return _CACHE[k]


def per_vcpu_h(fam, u, grid, coef, variant, perf=1.0, size="large", pue=None):
    """kgCO2e per delivered reference-vCPU-hour (NCU-h) for one family at per-vCPU utilisation u.
    variant: dict(mem=bool, emb='ccf_hostvcpu'|'ccf_hostvcpu128'|'ccf_hostmem'|'bz'|'none')."""
    ccf = coef["ccf"]; pue = pue or ccf["pue"]
    arch = C.FAMILY_ARCH[fam]
    it = f"{fam}.{size}"
    vcpu = {"large": 2, "xlarge": 4, "2xlarge": 8}[size]
    w = ccf["min_w"][arch] + u * (ccf["max_w"][arch] - ccf["min_w"][arch])
    kwh_inst = vcpu * w / 1000.0 + (_mem_extra(it, coef) * ccf["mem_coef"] if variant.get("mem", True) else 0.0)
    te = _te(fam)
    e = variant.get("emb", "ccf_hostvcpu")
    mem_gib = {"large": 8.0, "xlarge": 16.0, "2xlarge": 32.0}[size]
    if e == "ccf_hostvcpu":
        emb_inst = te * vcpu / C.HOST_VCPU[fam] / ccf["lifespan_h"]
    elif e == "ccf_hostvcpu128":
        emb_inst = te * vcpu / 128.0 / ccf["lifespan_h"]
    elif e == "ccf_hostmem":
        emb_inst = te * mem_gib / C.HOST_MEM_GIB[fam] / ccf["lifespan_h"]
    elif e == "bz":
        emb_inst = coef["bz_emb"][it]
    else:
        emb_inst = 0.0
    work = vcpu * perf          # NCU delivered per instance-hour at full allocation
    return (kwh_inst * pue * grid + emb_inst) / work


PROC_VARIANTS = {
    "V1_ccf_default": dict(mem=True, emb="ccf_hostvcpu"),
    "V2_no_memory_rule": dict(mem=False, emb="ccf_hostvcpu"),
    "V3_hostvcpu_equalised_128": dict(mem=True, emb="ccf_hostvcpu128"),
    "V4_host_memory_share": dict(mem=True, emb="ccf_hostmem"),
    "V5_boavizta_embodied": dict(mem=True, emb="bz"),
    "V6_operational_only": dict(mem=True, emb="none"),
    "V7_no_memory_rule_operational_only": dict(mem=False, emb="none"),
}


def processor_surface(coef, us=np.round(np.arange(0.05, 0.951, 0.05), 3), grids=np.round(np.arange(0.0, 0.801, 0.02), 3),
                      perfs=(0.85, 1.0, 1.2), intel="m6i", grav="m6g"):
    rows = []
    for vn, v in PROC_VARIANTS.items():
        for pf in perfs:
            for u in us:
                for g in grids:
                    a = per_vcpu_h(intel, u, g, coef, v, 1.0)
                    b = per_vcpu_h(grav, u, g, coef, v, pf)
                    rows.append(dict(variant=vn, perf_graviton=pf, utilisation=u, grid_kg_per_kwh=g,
                                     intel_kg_per_ncu_h=a, graviton_kg_per_ncu_h=b, graviton_minus_intel_pct=100 * (b / a - 1) if a > 0 else np.nan))
    return pd.DataFrame(rows)


def processor_breakeven(coef, variant, u, perf=1.0):
    """Grid intensity (kg/kWh) at which Graviton = Intel per NCU-h (linear in grid); nan if no crossing in [0, 2]."""
    a0, a1 = per_vcpu_h("m6i", u, 0.0, coef, variant), per_vcpu_h("m6i", u, 1.0, coef, variant)
    b0, b1 = per_vcpu_h("m6g", u, 0.0, coef, variant, perf), per_vcpu_h("m6g", u, 1.0, coef, variant, perf)
    da, db = a1 - a0, b1 - b0
    if abs(da - db) < 1e-15 or abs(b0 - a0) < 1e-15:   # parallel, or both zero at zero grid (operational-only): no crossing
        return float("nan")
    g = (b0 - a0) / (da - db)
    return float(g) if 0 <= g <= 2 else float("nan")


def web_variant_carbon(df, coef, variant, method="LB_CCF"):
    """Whole-life carbon of each design with the web+db tiers recomputed under a processor-allocation variant."""
    ccf = coef["ccf"]; pue = ccf["pue"]
    ef = df.region.map(coef["methods"]["LB_CCF" if method == "LB_CCF" else method])
    kwh_web = df.kwh_web - (0.0 if variant.get("mem", True) else df.kwh_web_mem)
    kwh_db = df.kwh_db - (0.0 if variant.get("mem", True) else df.kwh_db_mem)
    op = (kwh_web + kwh_db + df.kwh_db_storage + df.kwh_s3) * pue * ef
    e = variant.get("emb", "ccf_hostvcpu")

    def per_ih(it):
        fam, size = it.replace("db.", "").split(".")
        vcpu = {"large": 2, "xlarge": 4, "2xlarge": 8}[size]
        mem = {"large": 8.0, "xlarge": 16.0, "2xlarge": 32.0}[size]
        te, _ = C.ccf_embodied_total(fam)
        if e == "ccf_hostvcpu":
            return te * vcpu / C.HOST_VCPU[fam] / ccf["lifespan_h"]
        if e == "ccf_hostvcpu128":
            return te * vcpu / 128.0 / ccf["lifespan_h"]
        if e == "ccf_hostmem":
            return te * mem / C.HOST_MEM_GIB[fam] / ccf["lifespan_h"]
        if e == "bz":
            return coef["bz_emb"][it.replace("db.", "")]
        return 0.0
    wmap = {w: per_ih(w) for w in df.web.unique()}; dmap = {d: per_ih(d) for d in df.db.unique()}
    emb = df.inst_h * df.web.map(wmap) + df.db_inst_h * df.db.map(dmap)
    return op + emb


# ------------------------------------------------------------------------------------------------ reference-design single-lever MC helpers
REFERENCE = dict(scenario="USE", region="us-east-1", web="m6i.large", policy="static", purchase="od",
                 db="db.m6i.xlarge", az="Multi-AZ", s3="std", cdn=0)
CARBON_WITH_EMB = {m: f"co2_{m}" for m in M.METHODS}
CARBON_OP_ONLY = {f"{m}_op": f"op_{m}" for m in M.METHODS if m != "MB_AMZ"}


def ref_lever_definitions(df):
    d = df[df.scenario == REFERENCE["scenario"]]
    cleanest = {}
    ef = M.build_coef(M.PARAMS)["methods"]["LB_CCF"]
    for th in (80, 150):
        f = d[d[f"lat_ok_{th}"]]
        cleanest[th] = sorted(f.region.unique(), key=lambda r: ef[r])[0]
    L = [("graviton_web", "D2", dict(web="m6g.large")), ("amd_web", "D2", dict(web="m6a.large")),
         ("burstable_web", "D2", dict(web="t3.large")),
         ("autoscale_tt40", "D3", dict(policy="tt40")), ("autoscale_tt60", "D3", dict(policy="tt60")),
         ("autoscale_tt75", "D3", dict(policy="tt75")), ("scheduled_scaling", "D3", dict(policy="sched")),
         ("savings_plan_1y", "D4", dict(purchase="commit1y")), ("spot_above_floor", "D4", dict(purchase="spot")),
         ("graviton_db", "D5", dict(db="db.m6g.xlarge")), ("rightsize_db", "D5", dict(db="db.m6i.large")),
         ("single_az_db", "D5", dict(az="Single-AZ")),
         ("s3_ia_lifecycle", "D6", dict(s3="ia_lifecycle")), ("s3_intelligent_tiering", "D6", dict(s3="intelligent")),
         ("cdn_on", "D7", dict(cdn=1)),
         (f"region_cleanest_80ms_{cleanest[80]}", "D1", dict(region=cleanest[80])),
         (f"region_cleanest_150ms_{cleanest[150]}", "D1", dict(region=cleanest[150]))]
    return L, cleanest


def pick_ref(df, **kw):
    q = dict(REFERENCE); q.update(kw)
    m = np.ones(len(df), bool)
    for k, v in q.items():
        m &= (df[k] == v).values
    r = df[m]
    assert len(r) == 1, (q, len(r))
    return r.iloc[0]


def ref_lever_effects_once(df, levers):
    r0 = pick_ref(df)
    out = []
    for name, dec, kw in levers:
        r = pick_ref(df, **kw)
        row = dict(lever=name, decision=dec, d_cost_pct=100 * (r.cost_total / r0.cost_total - 1))
        for m, col in {**CARBON_WITH_EMB, **CARBON_OP_ONLY}.items():
            row[f"d_{m}_pct"] = 100 * (r[col] / r0[col] - 1) if r0[col] > 0 else float("nan")
        out.append(row)
    return pd.DataFrame(out)


def mc_subset_kwargs(levers):
    regs = sorted({REFERENCE["region"]} | {kw["region"] for _, _, kw in levers if "region" in kw})
    webs = sorted({REFERENCE["web"]} | {kw["web"] for _, _, kw in levers if "web" in kw})
    dbs = sorted({REFERENCE["db"]} | {kw["db"] for _, _, kw in levers if "db" in kw})
    return dict(regions=regs, web_types=webs, dbs=dbs, scenarios=[REFERENCE["scenario"]])
