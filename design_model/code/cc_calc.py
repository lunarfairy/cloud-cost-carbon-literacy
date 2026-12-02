"""cc_calc: cost and carbon calculator for ONE OR MORE designs of the three-tier teaching architecture.

Seven decisions in (region, web instance, scaling policy, purchase option, database class + AZ mode, S3 class, CDN)
plus a user scenario; out: annual cost by tier, carbon by component (operational electricity, allocated embodied)
under every accounting method, feasibility checks (latency, capacity, availability class), explicit exclusions and a
conditional Monte Carlo interval. The interval is CONDITIONAL on the frozen price snapshot, the model structure and the
stated parameter ranges (model.RANGES); it is not a prediction of a provider's reported footprint.

Python:
    from cc_calc import Calculator
    calc = Calculator()
    r = calc.evaluate(dict(region="us-east-1", web="m6i.large", policy="static", purchase="od",
                           db="db.m6i.xlarge", az="Multi-AZ", s3="std", cdn=0), scenario="USE", draws=1000)
    print(calc.render(r, arm="C"))
CLI:
    python cc_calc.py --region us-east-1 --web m6i.large --policy static --purchase od --db db.m6i.xlarge \
        --az Multi-AZ --s3 std --cdn 0 --scenario USE --threshold 150 --availability HA --draws 1000 --arm C \
        --json out.json --markdown out.md
Menus: regions = config.REGIONS; web = {m6i,m6a,m6g,t3,c6i}.{large,xlarge,2xlarge}; policy = static|tt40|tt60|tt75|sched;
purchase = od|commit1y|spot; db = db.m6i.large|db.m6i.xlarge|db.m6g.large|db.m6g.xlarge; az = Single-AZ|Multi-AZ;
s3 = std|ia_lifecycle|intelligent; cdn = 0|1; scenario = USE|WEU|AU; threshold = none|150|80; availability = HA|ANY."""
import os, sys, json, argparse, itertools
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prices, model as M, analyses as A1, carbon as C
from config import REGIONS, WEB_TYPES, DB_CLASSES, USER_SCENARIOS

DEC = ["region", "web", "policy", "purchase", "db", "az", "s3", "cdn"]
METHODS = ["LB_CCF", "LB_BZ", "LB_G25", "MB_LIST", "MB_LIST_RES", "MB_RES_ALL", "MB_AMZ"]
SEED_CALC = 20261130
EXCLUSIONS = [
    "CDN edge servers, edge network and CloudFront's own electricity and hardware (only the origin-side effect of the CDN is modelled)",
    "Application Load Balancer electricity and hardware (ALB is priced but has no carbon pathway)",
    "Internet and inter-region network transmission energy",
    "End-user devices",
    "Data-centre construction, cooling hardware and other non-IT embodied emissions beyond the allocated server share",
    "S3 hardware embodied emissions (S3 has an electricity term only); purchase option and S3 storage class have no carbon pathway",
    "Consequential (marginal) emissions of moving load; all factors are attributional annual averages",
    "Market-based columns are stylised limiting scenarios, not provider-reported values",
    "Tax, support plans, free-tier credits other than the modelled monthly CloudFront/data-transfer allowances",
]
SHORT = {"LB_CCF": "Location-based (CCF grid + CCF embodied) [primary]", "LB_BZ": "Location-based (Boavizta grid + embodied)",
         "LB_G25": "Location-based (Google 2025 grid + CCF embodied)", "MB_LIST": "Market-based limit: 2021 list = 0, others location",
         "MB_LIST_RES": "Market-based limit: 2021 list = 0, others residual mix", "MB_RES_ALL": "Market-based limit: no instruments (residual mix)",
         "MB_AMZ": "Market-based limit: all regions matched"}


class Calculator:
    def __init__(self, params=None):
        self.p = dict(params or M.PARAMS)
        dfp, self.attrs = prices.load_prices()
        self.pr = prices.price_lookup(dfp)
        self.prof = M.demand_profile(self.p)
        self.coef0 = M.build_coef(self.p)
        root = os.path.abspath(os.path.join(HERE, ".."))
        self.snapshot = {k: json.load(open(os.path.join(root, "data", "raw", "aws", fn), encoding="utf-8"))["manifest"]["hawkFilePublicationDate"]
                         for k, fn in [("ec2_us-east-1", "ec2_ondemand_us-east-1.json"), ("rds", "rds_postgresql_ondemand.json"),
                                       ("s3", "s3.json"), ("cloudfront", "cloudfront.json"), ("datatransfer", "datatransfer.json"), ("elb", "elb.json")]}

    # -------------------------------------------------------------------------------------------- core
    @staticmethod
    def _check(d):
        d = dict(d); d["cdn"] = int(d["cdn"])
        assert d["region"] in REGIONS and d["web"] in WEB_TYPES and d["db"] in DB_CLASSES, d
        assert d["policy"] in M.POLICIES and d["purchase"] in M.PURCHASES and d["az"] in M.AZS and d["s3"] in M.S3CLASSES, d
        return d

    def _eval_designs(self, q, designs, scenario):
        kw = dict(regions=sorted({d["region"] for d in designs}), web_types=sorted({d["web"] for d in designs}),
                  policies=sorted({d["policy"] for d in designs}), purchases=sorted({d["purchase"] for d in designs}),
                  dbs=sorted({d["db"] for d in designs}), azs=sorted({d["az"] for d in designs}), s3s=sorted({d["s3"] for d in designs}),
                  cdns=sorted({d["cdn"] for d in designs}), scenarios=[scenario])
        coef = dict(self.coef0)                      # identical to model.build_coef(q): only PUE depends on q
        coef["ccf"] = dict(self.coef0["ccf"], pue=q["pue"]) if q.get("pue") else dict(self.coef0["ccf"])
        df, aux = M.evaluate(q, self.pr, self.attrs, prof=self.prof, coef=coef, **kw)
        df = A1.add_extra_carbon(df, aux["coef"])
        rows = []
        for d in designs:
            m = np.ones(len(df), bool)
            for k in DEC:
                m &= (df[k] == d[k]).values
            assert m.sum() == 1, d
            rows.append(df[m].iloc[0])
        return rows, aux

    def _summ(self, r, coef, scenario, threshold, availability):
        cost = {k: float(r[k]) for k in ["cost_web", "cost_db", "cost_s3", "cost_alb", "cost_egress"]}
        cost["total"] = float(r["cost_total"]); cost["total_if_free_allowances_exhausted"] = float(r["cost_total_nofree"])
        carbon = {}
        for m in METHODS:
            col = A1.ccol(m); oc = A1.op_col(m)
            carbon[m] = dict(total=float(r[col]), operational=float(r[oc]), embodied=float(r[col] - r[oc]),
                             components=A1.component_split(r, coef, m))
        th = str(threshold)
        lat_ok = True if th == "none" else bool(r["rtt_ms"] <= float(th))
        feas = dict(price_available=bool(r["available"]), rtt_ms=float(r["rtt_ms"]), latency_threshold_ms=th, latency_ok=lat_ok,
                    web_peak_utilisation=float(r["max_util"]), web_capacity_ok=bool(r["cap_ok"]),
                    db_peak_utilisation=float(r["db_max_util"]), db_capacity_ok=bool(r["db_cap_ok"]),
                    availability_class=availability, availability_ok=(availability != "HA") or bool(r["ha_ok"]),
                    spot_peak_capacity_risk=bool(r["spot_peak_risk"]),
                    mean_web_instances=float(r["mean_n"]), max_web_instances=int(r["n_max"]))
        feas["feasible"] = bool(feas["price_available"] and lat_ok and feas["web_capacity_ok"] and feas["db_capacity_ok"] and feas["availability_ok"])
        return dict(cost_usd=cost, carbon_kg=carbon, feasibility=feas, kwh_total=float(r["kwh_total"]))

    def evaluate_many(self, designs, scenario="USE", threshold="150", availability="HA", draws=1000, seed=SEED_CALC):
        designs = [self._check(d) for d in designs]
        rows, aux = self._eval_designs(self.p, designs, scenario)
        out = [dict(inputs=dict(decisions=d, scenario=scenario, threshold_ms=str(threshold), availability=availability),
                    central=self._summ(r, aux["coef"], scenario, threshold, availability), exclusions=EXCLUSIONS,
                    snapshot=dict(price_map_publication=self.snapshot, coefficients="CCF trunk + coefficients repo, Boavizta 2.5.0, Google 2025 (see data/documentary_sources.csv)"))
               for d, r in zip(designs, rows)]
        if draws:
            S = {i: dict(cost=[], cap=[], **{m: [] for m in METHODS}, **{m + "_op": [] for m in METHODS}) for i in range(len(designs))}
            for j in range(draws):
                rng = np.random.default_rng([seed, j])
                q = M.perturb(self.p, rng, self.coef0)
                rr, _ = self._eval_designs(q, designs, scenario)
                for i, r in enumerate(rr):
                    S[i]["cost"].append(r["cost_total"]); S[i]["cap"].append(bool(r["cap_ok"] and r["db_cap_ok"]))
                    for m in METHODS:
                        S[i][m].append(r[A1.ccol(m)]); S[i][m + "_op"].append(r[A1.op_col(m)])
            self._draws = S
            for i, o in enumerate(out):
                s = S[i]
                q = lambda x: dict(p05=float(np.percentile(x, 5)), p50=float(np.percentile(x, 50)), p95=float(np.percentile(x, 95)))
                o["interval"] = dict(draws=draws, seed=seed, level="5th-95th percentile", conditional_on="frozen price snapshot, model structure, model.RANGES",
                                     cost_usd=q(s["cost"]), p_capacity_feasible=float(np.mean(s["cap"])),
                                     carbon_kg={m: q(s[m]) for m in METHODS}, operational_kg={m: q(s[m + "_op"]) for m in METHODS})
        return out

    def evaluate(self, design, **kw):
        return self.evaluate_many([design], **kw)[0]

    def compare(self, base, revised, **kw):
        """Paired comparison on common draws: change in cost and carbon (%), with intervals and P(reduction)."""
        a, b = self.evaluate_many([base, revised], **kw)
        res = dict(base=a, revised=b, change={})
        ca, cb = a["central"], b["central"]
        res["change"]["cost_pct"] = 100 * (cb["cost_usd"]["total"] / ca["cost_usd"]["total"] - 1)
        res["change"]["carbon_pct"] = {m: 100 * (cb["carbon_kg"][m]["total"] / ca["carbon_kg"][m]["total"] - 1) for m in METHODS}
        res["change"]["operational_pp"] = {m: 100 * (cb["carbon_kg"][m]["operational"] - ca["carbon_kg"][m]["operational"]) / ca["carbon_kg"][m]["total"] for m in METHODS}
        res["change"]["embodied_pp"] = {m: 100 * (cb["carbon_kg"][m]["embodied"] - ca["carbon_kg"][m]["embodied"]) / ca["carbon_kg"][m]["total"] for m in METHODS}
        if kw.get("draws", 1000):
            S = self._draws
            dc = 100 * (np.array(S[1]["cost"]) / np.array(S[0]["cost"]) - 1)
            res["change"]["interval"] = dict(cost_pct=dict(p05=float(np.percentile(dc, 5)), p50=float(np.median(dc)), p95=float(np.percentile(dc, 95)),
                                                           p_reduction=float((dc < 0).mean())))
            for m in METHODS:
                dy = 100 * (np.array(S[1][m]) / np.array(S[0][m]) - 1)
                res["change"]["interval"][f"carbon_pct_{m}"] = dict(p05=float(np.percentile(dy, 5)), p50=float(np.median(dy)),
                                                                    p95=float(np.percentile(dy, 95)), p_reduction=float((dy < 0).mean()))
        return res

    # -------------------------------------------------------------------------------------------- displays
    @staticmethod
    def render(r, arm="C", title=None):
        """Markdown display of one evaluated design as trial arm A (cost only), B (+ location-based point estimate)
        or C (+ intervals, component split, accounting disclosure and exclusions)."""
        c = r["central"]; d = r["inputs"]["decisions"]; f = c["feasibility"]
        L = []
        if title:
            L.append(f"### {title}\n")
        L.append("Design: " + ", ".join(f"{k}={v}" for k, v in d.items()) + f"; users: {r['inputs']['scenario']}\n")
        L.append(f"Feasibility: latency {f['rtt_ms']:.0f} ms vs limit {f['latency_threshold_ms']} ms ({'ok' if f['latency_ok'] else 'FAILS'}); "
                 f"web peak utilisation {100*f['web_peak_utilisation']:.0f}% ({'ok' if f['web_capacity_ok'] else 'FAILS'}); "
                 f"database peak utilisation {100*f['db_peak_utilisation']:.0f}% ({'ok' if f['db_capacity_ok'] else 'FAILS'}); "
                 f"availability class {f['availability_class']} ({'ok' if f['availability_ok'] else 'FAILS'})"
                 + ("; WARNING: spot instances above the 2-instance floor do not guarantee peak capacity during interruption" if f["spot_peak_capacity_risk"] else "") + "\n")
        cu = c["cost_usd"]
        L.append("| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |\n|---|---:|---:|---:|---:|---:|---:|")
        L.append(f"| Central | {cu['cost_web']:,.0f} | {cu['cost_db']:,.0f} | {cu['cost_s3']:,.0f} | {cu['cost_alb']:,.0f} | {cu['cost_egress']:,.0f} | {cu['total']:,.0f} |\n")
        if arm in ("B", "C"):
            k = c["carbon_kg"]["LB_CCF"]
            L.append(f"Estimated annual carbon (location-based, CCF method): **{k['total']:.1f} kgCO2e**\n")
        if arm == "C":
            iv = r.get("interval")
            if iv:
                L.append(f"Annual cost interval ({iv['level']}, {iv['draws']} draws): {iv['cost_usd']['p05']:,.0f} to {iv['cost_usd']['p95']:,.0f} USD; "
                         f"P(capacity feasible) = {iv['p_capacity_feasible']:.2f}\n")
            L.append("| Accounting convention | Total kgCO2e | Operational | Embodied (allocated) | Interval (5th-95th) |\n|---|---:|---:|---:|---|")
            for m in METHODS:
                k = c["carbon_kg"][m]
                ivs = f"{iv['carbon_kg'][m]['p05']:.1f} to {iv['carbon_kg'][m]['p95']:.1f}" if iv else "n/a"
                L.append(f"| {SHORT[m]} | {k['total']:.1f} | {k['operational']:.1f} | {k['embodied']:.1f} | {ivs} |")
            cs = c["carbon_kg"]["LB_CCF"]["components"]
            L.append(f"\nPrimary-method components (kg): web electricity {cs['op_web']:.1f}, database electricity {cs['op_db'] + cs['op_db_storage']:.1f}, "
                     f"S3 electricity {cs['op_s3']:.2f}, web hardware {cs['emb_web']:.1f}, database hardware {cs['emb_db']:.1f}.\n")
            L.append("Accounting disclosure: location-based rows use annual-average grid factors of the hosting region (attributional). "
                     "Market-based rows are stylised limiting scenarios (contractual instruments assumed, not verified). "
                     "The interval is conditional on the frozen price snapshot, the model structure and the stated coefficient ranges.\n")
            L.append("Not included: " + "; ".join(r["exclusions"]) + ".\n")
        return "\n".join(L)

    @staticmethod
    def render_change(cmp_, arm="C"):
        ch = cmp_["change"]
        L = [f"Change from baseline: cost {ch['cost_pct']:+.1f}%"]
        if arm in ("B", "C"):
            L[-1] += f"; carbon (location-based, CCF) {ch['carbon_pct']['LB_CCF']:+.1f}%"
        if arm == "C":
            iv = ch.get("interval", {})
            L.append("\n| Convention | Carbon change | of which operational (pp) | of which embodied (pp) | Interval (5th-95th) | P(reduction) |\n|---|---:|---:|---:|---|---:|")
            for m in METHODS:
                i = iv.get(f"carbon_pct_{m}")
                L.append(f"| {SHORT[m]} | {ch['carbon_pct'][m]:+.1f}% | {ch['operational_pp'][m]:+.1f} | {ch['embodied_pp'][m]:+.1f} | "
                         + (f"{i['p05']:+.1f}% to {i['p95']:+.1f}% | {i['p_reduction']:.2f} |" if i else "n/a | n/a |"))
            if "cost_pct" in iv:
                L.append(f"\nCost change interval: {iv['cost_pct']['p05']:+.1f}% to {iv['cost_pct']['p95']:+.1f}% (P(reduction) = {iv['cost_pct']['p_reduction']:.2f}).")
        return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k, dflt in [("region", "us-east-1"), ("web", "m6i.large"), ("policy", "static"), ("purchase", "od"), ("db", "db.m6i.xlarge"),
                    ("az", "Multi-AZ"), ("s3", "std")]:
        ap.add_argument("--" + k, default=dflt)
    ap.add_argument("--cdn", type=int, default=0); ap.add_argument("--scenario", default="USE", choices=list(USER_SCENARIOS))
    ap.add_argument("--threshold", default="150", choices=["none", "150", "80"]); ap.add_argument("--availability", default="HA", choices=["HA", "ANY"])
    ap.add_argument("--draws", type=int, default=1000); ap.add_argument("--seed", type=int, default=SEED_CALC)
    ap.add_argument("--arm", default="C", choices=["A", "B", "C"]); ap.add_argument("--json"); ap.add_argument("--markdown")
    a = ap.parse_args()
    d = dict(region=a.region, web=a.web, policy=a.policy, purchase=a.purchase, db=a.db, az=a.az, s3=a.s3, cdn=a.cdn)
    calc = Calculator()
    r = calc.evaluate(d, scenario=a.scenario, threshold=a.threshold, availability=a.availability, draws=a.draws, seed=a.seed)
    md = calc.render(r, arm=a.arm)
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8", newline="\n") as fj:
            json.dump(r, fj, indent=1)
    if a.markdown:
        os.makedirs(os.path.dirname(os.path.abspath(a.markdown)), exist_ok=True)
        with open(a.markdown, "w", encoding="utf-8", newline="\n") as fm:
            fm.write(md)
    print(md)


if __name__ == "__main__":
    main()
