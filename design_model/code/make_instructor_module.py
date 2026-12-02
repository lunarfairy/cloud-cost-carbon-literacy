"""Generate the instructor module (markdown + JSON) from cc_calc and packaged Study 1 results.
Usage: python design_model/code/make_instructor_module.py [--draws 1000] [--out-dir PATH]"""
import os, sys, json, argparse
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cc_calc
ROOT = os.path.abspath(os.path.join(HERE, "..")); DEFAULT_OUT = os.path.join(ROOT, "instructor")

BASE = dict(region="us-east-1", web="m6i.large", policy="static", purchase="od", db="db.m6i.xlarge", az="Multi-AZ", s3="std", cdn=0)
REVISED = dict(region="us-east-1", web="m6i.large", policy="tt60", purchase="commit1y", db="db.m6i.large", az="Multi-AZ", s3="std", cdn=1)
AU_BASE = dict(BASE, region="ap-southeast-2")
AU_REVISED = dict(REVISED, region="ap-southeast-2")
RERANK = {"D1": dict(region="us-east-1", web="m6i.large", policy="tt60", purchase="od", db="db.m6i.large", az="Multi-AZ", s3="std", cdn=0),
          "D2": dict(region="us-west-2", web="m6i.large", policy="tt60", purchase="od", db="db.m6i.large", az="Multi-AZ", s3="std", cdn=0),
          "D3": dict(region="eu-north-1", web="m6i.large", policy="tt60", purchase="od", db="db.m6i.large", az="Multi-AZ", s3="std", cdn=0),
          "D4": dict(region="eu-west-3", web="m6i.large", policy="tt60", purchase="od", db="db.m6i.large", az="Multi-AZ", s3="std", cdn=0),
          "D5": dict(region="ca-central-1", web="m6g.large", policy="tt60", purchase="od", db="db.m6g.large", az="Multi-AZ", s3="std", cdn=0)}
RANK_METHODS = ["LB_CCF", "LB_BZ", "LB_G25", "MB_LIST", "MB_RES_ALL", "MB_AMZ"]


def main(draws, out_dir=DEFAULT_OUT):
    os.makedirs(out_dir, exist_ok=True)
    def w(name, text):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    calc = cc_calc.Calculator()
    summary = {}
    # ---------------------------------------------------------------- case 1: same baseline + revision, three arms
    c1 = calc.compare(BASE, REVISED, scenario="USE", threshold="150", availability="HA", draws=draws)
    json.dump(c1, open(os.path.join(out_dir, "case1_USE_baseline_vs_revised.json"), "w", newline="\n"), indent=1)
    for arm, desc in [("A", "cost feedback only"), ("B", "cost + location-based carbon point estimate"),
                      ("C", "cost + carbon intervals, component split and accounting disclosure")]:
        t = [f"# Worked display, arm {arm} ({desc})\n",
             "Brief: campus portal for users in the US East; round-trip latency limit 150 ms; Multi-AZ database required (failover during exams).\n",
             calc.render(c1["base"], arm, "Baseline design (illustrative reference design)"),
             calc.render(c1["revised"], arm, "Revised design"), "### Change\n", calc.render_change(c1, arm)]
        w(f"case1_arm{arm}.md", "\n".join(t))
    summary["case1"] = dict(cost_change_pct=c1["change"]["cost_pct"], carbon_change_pct=c1["change"]["carbon_pct"],
                            interval=c1["change"].get("interval"))
    # ---------------------------------------------------------------- case 2: Australia, region fixed by data residency
    c2 = calc.compare(AU_BASE, AU_REVISED, scenario="AU", threshold="150", availability="HA", draws=draws)
    json.dump(c2, open(os.path.join(out_dir, "case2_AU_fixed_region.json"), "w", newline="\n"), indent=1)
    lr = pd.read_csv(os.path.join(ROOT, "results", "lever_robustness.csv"))
    au = lr[lr.tag == "AU|150|HA|region_fixed_ap-southeast-2"]
    nm = pd.read_csv(os.path.join(ROOT, "results", "lever_named.csv"))
    aun = nm[(nm.tag == "AU_R1_sydney") & (nm.target_feasible == True)]
    rows = ["| Lever | Class (AU, region fixed) | Starting designs | Share lowering cost | Share lowering carbon (primary) | Median cost change | Median carbon change (primary) | Median operational / embodied contribution (pp) |",
            "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in au[au.n_pairs > 0].sort_values("carbon_median_pct_LB_CCF").to_dict("records"):
        rows.append(f"| {r['label']} | {r['class']} | {r['n_pairs']} | {r['share_cost_down']:.2f} | {r['share_carbon_down_LB_CCF']:.2f} | "
                    f"{r['cost_median_pct']:+.1f}% | {r['carbon_median_pct_LB_CCF']:+.1f}% | {r['op_contrib_median_pp_LB_CCF']:+.1f} / {r['emb_contrib_median_pp_LB_CCF']:+.1f} |")
    rows2 = ["| Lever applied to the Sydney baseline | Cost change | Carbon change (primary) | Carbon change (no instruments, residual mix) |", "|---|---:|---:|---:|"]
    for r in aun.sort_values("d_carbon_pct_LB_CCF").itertuples():
        rows2.append(f"| {r.label} | {r.d_cost_pct:+.1f}% | {r.d_carbon_pct_LB_CCF:+.1f}% | {r.d_carbon_pct_MB_RES_ALL:+.1f}% |")
    t = ["# Worked case 2: Australian users, region fixed by data residency\n",
         "Relocation is unavailable: the data must stay in ap-southeast-2 (Sydney). The grid factor is therefore fixed and the "
         "carbon levers that remain act on how much hardware is provisioned and for how long.\n",
         "## Which levers matter when relocation is unavailable (all feasible HA starting designs in Sydney)\n", "\n".join(rows),
         "\n## Single levers applied to the Sydney version of the illustrative reference design\n",
         "Single-AZ is listed for comparison only: it violates the Multi-AZ requirement of the brief.\n", "\n".join(rows2),
         "\n## Arm C display: baseline and revised design in Sydney\n", calc.render(c2["base"], "C", "Baseline (Sydney)"),
         calc.render(c2["revised"], "C", "Revised (Sydney)"), calc.render_change(c2, "C")]
    w("case2_AU_fixed_region.md", "\n".join(t))
    summary["case2"] = dict(cost_change_pct=c2["change"]["cost_pct"], carbon_change_pct=c2["change"]["carbon_pct"])
    # ---------------------------------------------------------------- re-ranking worksheet
    ev = calc.evaluate_many(list(RERANK.values()), scenario="USE", threshold="150", availability="HA", draws=0)
    tab = []
    for (k, d), e in zip(RERANK.items(), ev):
        row = dict(design=k, **d, cost_usd=e["central"]["cost_usd"]["total"], feasible=e["central"]["feasibility"]["feasible"])
        for m in RANK_METHODS:
            row[m] = e["central"]["carbon_kg"][m]["total"]
        tab.append(row)
    tab = pd.DataFrame(tab)
    for m in RANK_METHODS:
        tab[f"rank_{m}"] = tab[m].round(3).rank(method="min").astype(int)
    tab.to_csv(os.path.join(out_dir, "reranking_answer_key.csv"), index=False, lineterminator="\n")
    ws = ["# Re-ranking exercise (worksheet)\n",
          "Five designs meet the same brief (US East users, 150 ms, Multi-AZ database). They differ only in hosting region and, for D5, processor.\n",
          "| Design | Region | Web | Database | Annual cost (USD) |", "|---|---|---|---|---:|"]
    for r in tab.itertuples():
        ws.append(f"| {r.design} | {r.region} | {r.web} | {r.db} | {r.cost_usd:,.0f} |")
    ws += ["\n1. Predict: rank the five designs from lowest to highest annual carbon. Write down the information you used.",
           "2. Compare: rank them again using (a) location-based annual-average grid factors and (b) a market-based limiting scenario in which every region's electricity is matched by contractual instruments. Use the calculator (`python design_model/code/cc_calc.py ...`) or the table your instructor provides.",
           "3. Revise: which ranking would you use to justify a hosting choice to the university's sustainability office, and why? Which pairs change order, and which pairs become ties?",
           "4. Justify: write at most 150 words naming the convention, its system boundary and one quantity it omits.\n"]
    w("reranking_worksheet.md", "\n".join(ws))
    ak = ["# Re-ranking exercise: answer key (instructor only)\n", "Ranks use method='min' (ties share the lowest rank).\n",
          "| Design | Region | " + " | ".join(RANK_METHODS) + " |", "|---|---|" + "---:|" * len(RANK_METHODS)]
    for r in tab.itertuples():
        ak.append(f"| {r.design} | {r.region} | " + " | ".join(f"{getattr(r, m):.1f} kg (rank {getattr(r, 'rank_' + m)})" for m in RANK_METHODS) + " |")
    ak.append("\nUnder the all-matched limiting scenario operational emissions are zero and D1-D4 tie on allocated embodied emissions; "
              "D5 differs only through the processor-allocation convention (see the processor surface). Under location-based factors region order follows grid intensity.")
    w("reranking_answer_key.md", "\n".join(ak))
    summary["rerank"] = tab.to_dict("records")
    json.dump(summary, open(os.path.join(out_dir, "instructor_summary.json"), "w", newline="\n"), indent=1, default=float)
    print("instructor module written to", out_dir)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--out-dir", default=DEFAULT_OUT)
    args = ap.parse_args()
    main(args.draws, args.out_dir)
