"""Cost + carbon model of the three-tier AWS design space (EC2/ALB/ASG web tier, RDS PostgreSQL, S3, CloudFront).
All parameters are in PARAMS (central values) and RANGES (Monte Carlo ranges); central parameters and Monte Carlo ranges."""
import math, copy
import numpy as np
import pandas as pd
from config import REGIONS, WEB_TYPES, DB_CLASSES, USER_SCENARIOS, LATENCY_THRESHOLDS_MS
import carbon as C

HOURS = 8760
SEED = 20261105
POLICIES = ["static", "tt40", "tt60", "tt75", "sched"]
PURCHASES = ["od", "commit1y", "spot"]
AZS = ["Single-AZ", "Multi-AZ"]
S3CLASSES = ["std", "ia_lifecycle", "intelligent"]
CDNS = [0, 1]
CF_GEO = {"AU": "Australia", "WEU": "EU", "USE": "United States"}
METHODS = ["LB_CCF", "LB_BZ", "LB_G25", "MB_LIST", "MB_AMZ"]

PARAMS = dict(
    # --- workload (campus-scale web application; local time of the user population)
    pv_peak=20.0,                    # page views per second in the annual peak hour
    diurnal=[0.10, 0.07, 0.05, 0.05, 0.06, 0.10, 0.20, 0.40, 0.65, 0.85, 0.95, 1.00,
             0.95, 0.95, 1.00, 0.95, 0.85, 0.75, 0.70, 0.75, 0.80, 0.70, 0.45, 0.22],
    weekly=[1.00, 1.00, 1.00, 0.95, 0.85, 0.50, 0.65],   # Mon..Sun
    season_break=0.30, season_teaching=1.00, season_registration=1.60, season_exams=1.30, season_summer=0.50,
    sem_weeks=[(6, 19), (36, 49)],   # teaching weeks (ISO-like week index from 1); first 2 = registration, last 2 = exams
    summer_weeks=(26, 31),
    noise_sd=0.10, noise_phi=0.70,   # AR(1) log-normal hourly noise
    dyn_req_per_pv=3, static_req_per_pv=3,
    cpu_dyn_per_pv=0.30,             # NCU-seconds (reference m6i vCPU-seconds) per page view, dynamic part
    cpu_static_per_req=0.010,        # NCU-seconds per static asset request served by the web tier
    mb_uncached_per_pv=0.10,         # MB per page view not cacheable (HTML/JSON + document downloads)
    mb_static_per_pv=0.14,           # MB per page view of cacheable static assets
    db_cpu_per_pv=0.040,             # DB NCU-seconds per page view
    cdn_hit=0.90,                    # CloudFront hit ratio for static assets (dynamic requests not cached)
    burst=1.20,                      # within-hour peak / hourly mean demand
    web_umax=0.95, db_umax=0.80,     # capacity feasibility: within-hour peak utilisation limits
    static_target=0.60, sched_target=0.60, min_instances=2,
    perf={"m6i": 1.00, "m6a": 0.95, "m6g": 1.00, "t3": 0.85, "c6i": 1.05},  # per-vCPU throughput vs m6i
    t3_surplus_usd_per_vcpu_h=0.05,  # T3 Unlimited surplus credits, Linux (AWS EC2 burstable pricing page)
    t3_baseline={"large": 0.30, "xlarge": 0.40, "2xlarge": 0.40},  # CCF BURSTABLE_INSTANCE_BASELINE_UTILIZATION
    rds_storage_gb=100.0,
    s3_gb=2000.0, s3_objects=1_000_000, s3_obj_mb=2.0, s3_get_per_pv=0.02, s3_put_per_month=50_000,
    s3_ia_young_share=0.05, s3_ia_get_share=0.30,
    s3_it_tiers=(0.15, 0.25, 0.60),  # frequent / infrequent / archive-instant byte shares under Intelligent-Tiering
    alb_new_conn_per_pv=1.0, alb_keepalive_s=30.0,
    dto_free_gb_month=100.0, cf_free_gb_month=1024.0, cf_free_requests_month=10_000_000,
    rds_ri_discount_scale=1.0,       # RDS 1-yr no-upfront RI discount = scale * EC2 Instance SP discount (same family, region)
    spot_scale=1.0,
    # --- latency model
    fibre_km_per_ms=200.0, route_inflation=2.0, rtt_overhead_ms=5.0,
    # --- carbon uncertainty multipliers (1 = central)
    pue=None, arch_scale={}, emb_scale={}, ef_scale={},
    # --- workload-shape exponent (1.0 = baseline profile). s -> k * s**gamma with k preserving annual page views
    profile_gamma=1.0,
)

RANGES = dict(  # Monte Carlo ranges (uniform)
    watts=(0.7, 1.3), pue=(1.10, 1.20), emb=(0.5, 1.5), ef=(0.8, 1.2),
    perf={"m6i": (1.0, 1.0), "m6a": (0.85, 1.05), "m6g": (0.85, 1.20), "t3": (0.75, 0.95), "c6i": (1.00, 1.15)},
    cdn_hit=(0.80, 0.95), rds_ri_discount_scale=(0.85, 1.15), spot_scale=(0.8, 1.2),
)


# ----------------------------------------------------------------------------------------------- workload
def demand_profile(p, seed=SEED):
    h = np.arange(HOURS)
    hod, day = h % 24, h // 24
    dow = day % 7                                   # year starts on a Monday
    week = day // 7 + 1
    season = np.full(HOURS, p["season_break"])
    for a, b in p["sem_weeks"]:
        m = (week >= a) & (week <= b)
        season[m] = p["season_teaching"]
        season[(week >= a) & (week <= a + 1)] = p["season_registration"]
        season[(week >= b - 1) & (week <= b)] = p["season_exams"]
    sa, sb = p["summer_weeks"]
    season[(week >= sa) & (week <= sb)] = p["season_summer"]
    det = np.array(p["diurnal"])[hod] * np.array(p["weekly"])[dow] * season
    rng = np.random.default_rng(seed)
    eps = rng.normal(0, p["noise_sd"] * math.sqrt(1 - p["noise_phi"] ** 2), HOURS)
    z = np.zeros(HOURS)
    z[0] = rng.normal(0, p["noise_sd"])
    for t in range(1, HOURS):
        z[t] = p["noise_phi"] * z[t - 1] + eps[t]
    real = det * np.exp(z)
    scale = real.max()
    s_real, s_det = real / scale, det / scale
    g = p.get("profile_gamma", 1.0)
    if g != 1.0:  # workload-shape sensitivity: same annual volume, different peak-to-mean ratio
        k = s_real.sum() / (s_real ** g).sum()
        s_real, s_det = k * s_real ** g, k * s_det ** g
    # scheduled-scaling plan: max of the noise-free profile in each (season level, weekday/weekend, 4-h block) cell
    key = pd.Series(list(zip(np.round(season, 3), dow >= 5, hod // 4)))
    plan = pd.Series(s_det).groupby(key).transform("max").values
    month = pd.to_datetime("2025-01-01") + pd.to_timedelta(h, unit="h")
    return dict(s=s_real, s_det=s_det, plan=plan, month=month.month.values - 1, week=week, season=season)


def loads(p, prof, cdn):
    pv = p["pv_peak"] * prof["s"]                                     # page views / s (hourly mean)
    static_frac = (1 - p["cdn_hit"]) if cdn else 1.0
    web = pv * (p["cpu_dyn_per_pv"] + p["static_req_per_pv"] * static_frac * p["cpu_static_per_req"])
    web_plan = p["pv_peak"] * prof["plan"] * (p["cpu_dyn_per_pv"] + p["static_req_per_pv"] * static_frac * p["cpu_static_per_req"])
    db = pv * p["db_cpu_per_pv"]
    mb_origin = p["mb_uncached_per_pv"] + p["mb_static_per_pv"] * static_frac
    mb_total = p["mb_uncached_per_pv"] + p["mb_static_per_pv"]
    return dict(pv=pv, web=web, web_plan=web_plan, db=db, mb_origin=mb_origin, mb_total=mb_total)


# ----------------------------------------------------------------------------------------------- tiers
def _fam(it):
    return it.replace("db.", "").split(".")[0]


def web_sim(itype, policy, L, p, attrs):
    fam, size = itype.split(".")
    vcpu = attrs[itype]["vcpu"]
    cap = vcpu * p["perf"][fam]
    D = L["web"]
    mn = p["min_instances"]
    if policy == "static":
        n = np.full(HOURS, max(mn, math.ceil(D.max() / (cap * p["static_target"]))))
    elif policy.startswith("tt"):
        tgt = int(policy[2:]) / 100.0
        n = np.maximum(mn, np.ceil(D / (cap * tgt))).astype(int)
    elif policy == "sched":
        n = np.maximum(mn, np.ceil(L["web_plan"] / (cap * p["sched_target"]))).astype(int)
    u = D / (n * cap)
    cap_ok = bool((p["burst"] * u).max() <= p["web_umax"])
    surplus = 0.0
    if fam == "t3":
        base = p["t3_baseline"][size] * vcpu       # credits earned per instance-hour (vCPU-h)
        bmax, bal = 24 * base, 24 * base
        use = u * vcpu
        for t in range(HOURS):
            bal = min(bmax, bal + base - use[t])
            if bal < 0:
                surplus += -bal * n[t]
                bal = 0.0
    return dict(n=n, u=u, cap_ok=cap_ok, surplus_vcpu_h=surplus, inst_h=float(n.sum()), max_util=float(u.max()))


def power_kwh_mem(itype, n, coef):
    """Memory component of power_kwh (kWh), i.e. the CCF additional-memory rule term."""
    return float(np.sum(n * C.memory_extra_gb(itype, coef["ccf"]) * coef["ccf"]["mem_coef"]))


def power_kwh(itype, n, u, vcpu, coef, p):
    """CCF compute + memory energy (kWh, before PUE) for n instances at per-vCPU utilisation u (arrays)."""
    ccf = coef["ccf"]
    arch = C.FAMILY_ARCH[_fam(itype)]
    smin, smax = p["arch_scale"].get(arch, (1.0, 1.0))
    wmin, wmax = ccf["min_w"][arch] * smin, ccf["max_w"][arch] * smax
    wmax = max(wmax, wmin)
    mem = C.memory_extra_gb(itype, ccf)
    return float(np.sum(n * (vcpu * (wmin + u * (wmax - wmin)) / 1000.0 + mem * ccf["mem_coef"])))


def embodied_per_ih(itype, vcpu, coef, p, source):
    fam = _fam(itype)
    sc = p["emb_scale"].get((source, fam), 1.0)
    if source == "CCF":
        te, _ = C.ccf_embodied_total(fam)
        return te * vcpu / C.HOST_VCPU[fam] / coef["ccf"]["lifespan_h"] * sc
    bz = coef["bz_emb"][itype.replace("db.", "")]
    return bz * sc


def web_tables(p, prof, coef, prices, attrs, types=WEB_TYPES, policies=POLICIES, cdns=CDNS):
    rows = []
    for cdn in cdns:
        L = loads(p, prof, cdn)
        for it in types:
            vcpu = attrs[it]["vcpu"]
            for pol in policies:
                s = web_sim(it, pol, L, p, attrs)
                rows.append(dict(web=it, policy=pol, cdn=cdn, cap_ok=s["cap_ok"], inst_h=s["inst_h"], max_util=s["max_util"],
                                 mean_n=s["inst_h"] / HOURS, surplus_vcpu_h=s["surplus_vcpu_h"], n_max=int(s["n"].max()),
                                 kwh_web_mem=power_kwh_mem(it, s["n"], coef),
                                 kwh_web=power_kwh(it, s["n"], s["u"], vcpu, coef, p),
                                 emb_ccf_web=s["inst_h"] * embodied_per_ih(it, vcpu, coef, p, "CCF"),
                                 emb_bz_web=s["inst_h"] * embodied_per_ih(it, vcpu, coef, p, "BZ"),
                                 n_series=s["n"]))
    return pd.DataFrame(rows)


def web_cost(row, region, purchase, pr, p):
    it = row["web"]
    od = pr[(region, f"ec2_od:{it}")]
    n = row["n_series"]
    if not od == od:
        return float("nan")
    if purchase == "od":
        c = n.sum() * od
    elif purchase == "commit1y":
        sp = pr[(region, f"sp_compute_1y_nu:{it}")]
        best = None
        for k in range(0, int(n.max()) + 1):
            v = k * sp * HOURS + np.maximum(n - k, 0).sum() * od
            best = v if best is None or v < best else best
        c = best
    else:  # spot above the HA floor
        spot = pr[(region, f"spot:{it}")] * p["spot_scale"]
        if not spot == spot:
            return float("nan")
        base = np.minimum(n, p["min_instances"])
        c = base.sum() * od + (n - base).sum() * spot
    return c + row["surplus_vcpu_h"] * p["t3_surplus_usd_per_vcpu_h"]


def db_tables(p, prof, coef, attrs_db):
    L = loads(p, prof, 0)
    ccf = coef["ccf"]
    rows = []
    for cl in attrs_db:
        fam = _fam(cl)
        vcpu = attrs_db[cl]
        u = L["db"] / (vcpu * p["perf"][fam])
        ok = bool((p["burst"] * u).max() <= p["db_umax"])
        for az in AZS:
            r = 2 if az == "Multi-AZ" else 1                         # CCF RDS_MULTI_AZ replication factor
            kwh = r * power_kwh(cl, np.ones(HOURS), u, vcpu, coef, p)
            kwh_st = r * p["rds_storage_gb"] / 1000.0 * ccf["ssd_wh_tbh"] / 1000.0 * HOURS
            rows.append(dict(db=cl, az=az, db_cap_ok=ok, db_max_util=float(u.max()), kwh_db=kwh, kwh_db_storage=kwh_st,
                             kwh_db_mem=r * power_kwh_mem(cl, np.ones(HOURS), coef), db_inst_h=float(r * HOURS),
                             emb_ccf_db=r * HOURS * embodied_per_ih(cl, vcpu, coef, p, "CCF"),
                             emb_bz_db=r * HOURS * embodied_per_ih(cl, vcpu, coef, p, "BZ")))
    return pd.DataFrame(rows)


def db_cost(cl, az, region, purchase, pr, p):
    od = pr[(region, f"rds_od:{cl}:{az}")]
    st = pr[(region, f"rds_storage_gb3:{az}")] if (region, f"rds_storage_gb3:{az}") in pr else pr[(region, f"rds_storage_gp3:{az}")]
    c_store = p["rds_storage_gb"] * st * 12
    if purchase == "commit1y":
        ef = "m6g.large" if "m6g" in cl else "m6i.large"
        d = 1 - pr[(region, f"sp_instance_1y_nu:{ef}")] / pr[(region, f"ec2_od:{ef}")]
        return od * (1 - d * p["rds_ri_discount_scale"]) * HOURS + c_store
    return od * HOURS + c_store


def s3_cost(region, cls, pr, p, pv_month):
    g = lambda k: pr[(region, k)]
    gb, gets, puts = p["s3_gb"], pv_month * p["s3_get_per_pv"], p["s3_put_per_month"]
    if cls == "std":
        m = gb * g("s3_std_storage") + gets * g("s3_get_std") + puts * g("s3_put_std")
    elif cls == "ia_lifecycle":
        y = p["s3_ia_young_share"]; gi = p["s3_ia_get_share"]
        m = (gb * y * g("s3_std_storage") + gb * (1 - y) * g("s3_ia_storage")
             + gets * ((1 - gi) * g("s3_get_std") + gi * g("s3_get_ia")) + puts * g("s3_put_std")
             + puts * g("s3_transition_ia") + gets * gi * p["s3_obj_mb"] / 1000.0 * g("s3_retrieval_ia"))
    else:
        f, i, a = p["s3_it_tiers"]
        m = (gb * (f * g("s3_it_frequent") + i * g("s3_it_infrequent") + a * g("s3_it_archive_instant"))
             + p["s3_objects"] * g("s3_it_monitoring") + gets * g("s3_get_it") + puts * g("s3_put_it"))
    return m.sum() if hasattr(m, "sum") else m


def edge_cost(region, cdn, scen, pr, p, prof):
    """ALB (hours + LCU) and internet egress (EC2 DTO or CloudFront) for one region/CDN/user scenario."""
    L = loads(p, prof, cdn)
    pv = L["pv"]
    gb_h_origin = pv * 3600 * L["mb_origin"] / 1000.0
    new_conn = pv * p["alb_new_conn_per_pv"]
    lcu = np.maximum.reduce([new_conn / 25.0, new_conn * p["alb_keepalive_s"] / 3000.0, gb_h_origin / 1.0])
    alb = HOURS * pr[(region, "alb_hour")] + lcu.sum() * pr[(region, "alb_lcu_hour")]
    gb_month = np.bincount(prof["month"], weights=pv * 3600 * L["mb_total"] / 1000.0, minlength=12)
    req_month = np.bincount(prof["month"], weights=pv * 3600 * (p["dyn_req_per_pv"] + p["static_req_per_pv"]), minlength=12)
    if cdn:
        geo = CF_GEO[scen]
        egress = (np.maximum(gb_month - p["cf_free_gb_month"], 0).sum() * pr[("cf:" + geo, "cf_dto_first10tb")]
                  + np.maximum(req_month - p["cf_free_requests_month"], 0).sum() * pr[("cf:" + geo, "cf_https_request")])
        egress_nofree = gb_month.sum() * pr[("cf:" + geo, "cf_dto_first10tb")] + req_month.sum() * pr[("cf:" + geo, "cf_https_request")]
    else:
        egress = np.maximum(gb_month - p["dto_free_gb_month"], 0).sum() * pr[(region, "dto_internet_first10tb")]
        egress_nofree = gb_month.sum() * pr[(region, "dto_internet_first10tb")]
    # GB served from CDN edge caches (static bytes x hit ratio); 0 without CDN
    gb_edge = float((pv * 3600 * p["mb_static_per_pv"] * p["cdn_hit"] / 1000.0).sum()) if cdn else 0.0
    edge_cost.last = dict(egress_nofree=egress_nofree, gb_edge=gb_edge)
    return alb, egress, gb_month.sum()


# ----------------------------------------------------------------------------------------------- latency
def gc_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def rtt_ms(scen, region, p):
    _, la, lo = USER_SCENARIOS[scen]
    _, rla, rlo, _g = REGIONS[region]
    d = gc_km(la, lo, rla, rlo)
    return 2 * d * p["route_inflation"] / p["fibre_km_per_ms"] + p["rtt_overhead_ms"], d


# ----------------------------------------------------------------------------------------------- assembly
def build_coef(p):
    coef = C.coefficients()
    coef["bz_emb"] = C.boavizta_embodied()
    if p.get("pue"):
        coef["ccf"] = dict(coef["ccf"], pue=p["pue"])
    return coef


def carbon_columns(df, coef, p, regions_col="region"):
    """Add operational and embodied carbon (kg/yr) for each accounting method."""
    pue = coef["ccf"]["pue"]
    kwh = (df["kwh_web"] + df["kwh_db"] + df["kwh_db_storage"] + coef["kwh_s3"]) * pue
    df["kwh_total"] = kwh
    for m in METHODS:
        ef = {r: v * p["ef_scale"].get((m if m != "MB_LIST" else "LB_CCF", r), 1.0) for r, v in coef["methods"][m].items()}
        if m == "MB_LIST":
            ef = {r: (0.0 if r in C.MB_LIST_2021 else v) for r, v in ef.items()}
        df[f"op_{m}"] = kwh * df[regions_col].map(ef)
    df["emb_CCF"] = df["emb_ccf_web"] + df["emb_ccf_db"]
    df["emb_BZ"] = df["emb_bz_web"] + df["emb_bz_db"]
    for m in METHODS:
        df[f"co2_{m}"] = df[f"op_{m}"] + (df["emb_BZ"] if m == "LB_BZ" else df["emb_CCF"])
    return df


def evaluate(p, prices_lookup, attrs, regions=None, web_types=None, policies=None, purchases=None, dbs=None,
             azs=None, s3s=None, cdns=None, scenarios=None, coef=None, prof=None):
    """Evaluate the (sub)factorial; returns a DataFrame with decisions, feasibility, cost and carbon columns."""
    regions = regions or list(REGIONS); web_types = web_types or WEB_TYPES; policies = policies or POLICIES
    purchases = purchases or PURCHASES; dbs = dbs or DB_CLASSES; azs = azs or AZS; s3s = s3s or S3CLASSES
    cdns = cdns if cdns is not None else CDNS; scenarios = scenarios or list(USER_SCENARIOS)
    coef = coef or build_coef(p)
    prof = prof or demand_profile(p)
    pr = prices_lookup
    ccf = coef["ccf"]
    coef["kwh_s3"] = p["s3_gb"] / 1000.0 * ccf["hdd_wh_tbh"] / 1000.0 * ccf["rep_s3"] * HOURS
    W = web_tables(p, prof, coef, pr, attrs, web_types, policies, cdns)
    attrs_db = {cl: attrs[cl[3:]]["vcpu"] if cl[3:] in attrs else int({"large": 2, "xlarge": 4}[cl.split(".")[-1]]) for cl in dbs}
    Dt = db_tables(p, prof, coef, attrs_db)
    Dt = Dt[Dt.db.isin(dbs) & Dt.az.isin(azs)]
    pv_month = np.bincount(prof["month"], weights=p["pv_peak"] * prof["s"] * 3600, minlength=12)
    # web cost per region x purchase
    wc = []
    for r in regions:
        for row in W.to_dict("records"):
            for pu in purchases:
                wc.append(dict(region=r, web=row["web"], policy=row["policy"], cdn=row["cdn"], purchase=pu,
                               cost_web=web_cost(row, r, pu, pr, p)))
    WC = pd.DataFrame(wc).merge(W.drop(columns=["n_series"]), on=["web", "policy", "cdn"])
    dc = [dict(region=r, db=d, az=a, purchase=pu, cost_db=db_cost(d, a, r, pu, pr, p))
          for r in regions for d in dbs for a in azs for pu in purchases]
    DC = pd.DataFrame(dc).merge(Dt, on=["db", "az"])
    sc = pd.DataFrame([dict(region=r, s3=s, cost_s3=s3_cost(r, s, pr, p, pv_month)) for r in regions for s in s3s])
    ec = []
    for scen in scenarios:
        for r in regions:
            rtt, dkm = rtt_ms(scen, r, p)
            for cdn in cdns:
                alb, egress, gb = edge_cost(r, cdn, scen, pr, p, prof)
                ex = edge_cost.last
                ec.append(dict(scenario=scen, region=r, cdn=cdn, cost_alb=alb, cost_egress=egress, rtt_ms=rtt, dist_km=dkm,
                               cost_egress_nofree=ex["egress_nofree"], gb_egress=gb, gb_edge=ex["gb_edge"]))
    EC = pd.DataFrame(ec)
    df = WC.merge(DC, on=["region", "purchase"]).merge(sc, on="region").merge(EC, on=["region", "cdn"])
    df["available"] = df["cost_web"].notna()
    df["cost_total"] = df[["cost_web", "cost_db", "cost_s3", "cost_alb", "cost_egress"]].sum(axis=1, min_count=5)
    df["cap_feasible"] = df["cap_ok"] & df["db_cap_ok"]
    for th in LATENCY_THRESHOLDS_MS:
        lab = "lat_ok_none" if th is None else f"lat_ok_{th}"
        df[lab] = True if th is None else (df["rtt_ms"] <= th)
    df = carbon_columns(df, coef, p)
    df["annual_pv"] = pv_month.sum()
    # availability class, spot peak-capacity flag, no-free-allowance billing case
    df["ha_ok"] = df["az"] == "Multi-AZ"
    df["spot_peak_risk"] = (df["purchase"] == "spot") & (df["n_max"] > p["min_instances"])
    df["cost_total_nofree"] = df["cost_total"] - df["cost_egress"] + df["cost_egress_nofree"]
    df["kwh_s3"] = coef["kwh_s3"]
    return df, dict(prof=prof, coef=coef, W=W, Dt=Dt, pv_month=pv_month)


def perturb(p, rng, coef):
    """Draw one Monte Carlo parameter set."""
    q = copy.deepcopy(p)
    R = RANGES
    archs = set(C.FAMILY_ARCH.values())
    q["arch_scale"] = {a: (rng.uniform(*R["watts"]), rng.uniform(*R["watts"])) for a in sorted(archs)}
    q["pue"] = rng.uniform(*R["pue"])
    q["emb_scale"] = {(s, f): rng.uniform(*R["emb"]) for s in ["CCF", "BZ"] for f in sorted(C.FAMILY_ARCH)}
    q["ef_scale"] = {(m, r): rng.uniform(*R["ef"]) for m in ["LB_CCF", "LB_BZ", "LB_G25"] for r in REGIONS}
    q["perf"] = {f: rng.uniform(*R["perf"][f]) for f in sorted(R["perf"])}
    q["cdn_hit"] = rng.uniform(*R["cdn_hit"])
    q["rds_ri_discount_scale"] = rng.uniform(*R["rds_ri_discount_scale"])
    q["spot_scale"] = rng.uniform(*R["spot_scale"])
    return q
