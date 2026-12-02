"""Study 1 main and supplementary figures (PDF + PNG, 300 dpi, greyscale-safe, no in-figure titles).
Drawn from packaged tidy results in design_model/results/.
Usage: python design_model/code/figures.py [--out-dir PATH]"""
import os, sys, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carbon as C
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

B, S = 8.5, 7.5
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "<", ">", "p", "h", "*"]
CLASS_ORDER = ["service-preserving co-benefit", "availability-degrading trade-off", "cost-only by model construction",
               "boundary-dependent small effect", "convention-dependent / contested", "negligible in this scenario"]
CLASS_SHORT = {"service-preserving co-benefit": "(i) Service-preserving co-benefit", "availability-degrading trade-off": "(ii) Availability-degrading trade-off",
               "cost-only by model construction": "(iii) Cost-only by model construction", "boundary-dependent small effect": "(iv) Boundary-dependent small effect",
               "convention-dependent / contested": "(v) Convention-dependent / contested", "negligible in this scenario": "Negligible in this scenario"}
BOX = dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85)


def style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": B, "axes.labelsize": B, "xtick.labelsize": S, "ytick.labelsize": S,
                         "legend.fontsize": S, "legend.frameon": False, "xtick.direction": "out", "ytick.direction": "out",
                         "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                         "ytick.major.width": 0.6, "savefig.dpi": 300, "figure.dpi": 150, "pdf.fonttype": 42})


def save(fig, base):
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    fig.savefig(base + ".pdf"); fig.savefig(base + ".png"); plt.close(fig)


def _row(ds, design):
    v = design.split("|"); m = np.ones(len(ds), bool)
    for k, x in zip(["region", "web", "policy", "purchase", "db", "az", "s3", "cdn"], v):
        m &= (ds[k].astype(str) == x).values
    return ds[m].iloc[0]


def fig1(root, out):
    style()
    R = os.path.join(root, "results")
    ds = pd.read_parquet(os.path.join(R, "design_space.parquet"))
    h = pd.read_csv(os.path.join(R, "headline.csv"), dtype={"threshold_ms": str})
    fr = pd.read_csv(os.path.join(R, "frontier.csv"), dtype={"threshold_ms": str})
    ef = C.coefficients()["methods"]["LB_CCF"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.2), sharey=True, layout="constrained")
    base = ds[(ds.scenario == "USE") & ds.available & ds.cap_feasible & ds.lat_ok_150]
    regs = sorted(base.region.unique(), key=lambda r: ef[r])
    cmap = plt.get_cmap("viridis"); cols = {r: cmap(i / max(1, len(regs) - 1) * 0.9) for i, r in enumerate(regs)}
    ref = base[(base.region == "us-east-1") & (base.web == "m6i.large") & (base.policy == "static") & (base.purchase == "od") &
               (base.db == "db.m6i.xlarge") & (base.az == "Multi-AZ") & (base.s3 == "std") & (base.cdn == 0)].iloc[0]
    for ax, av, letter in [(axes[0], "HA", "a"), (axes[1], "ANY", "b")]:
        d = base if av == "ANY" else base[base.ha_ok]
        for i, r in enumerate(regs):
            x = d[d.region == r]
            ax.scatter(x.cost_total / 1000, x.co2_LB_CCF, s=2.5, marker=MARKERS[i], color=cols[r], alpha=0.22, lw=0, rasterized=True)
        f = fr[(fr.scenario == "USE") & (fr.threshold_ms == "150") & (fr.avail == av) & (fr.method == "LB_CCF")].sort_values("cost_total")
        ax.step(f.cost_total / 1000, f.carbon_kg, where="post", color="black", lw=1.1, zorder=5)
        ax.scatter(f.cost_total / 1000, f.carbon_kg, s=9, color="black", zorder=6)
        hh = h[(h.scenario == "USE") & (h.threshold_ms == "150") & (h.avail == av) & (h.spot == "incl") & (h.method == "LB_CCF")].iloc[0]
        ec = _row(d, hh.eff_cost_endpoint_design); ek = _row(d, hh.eff_carbon_endpoint_design)
        tie = d[d.cost_total <= hh.cost_min_usd * (1 + 1e-9) + 1e-9].sort_values("co2_LB_CCF").iloc[-1]
        ax.scatter([ec.cost_total / 1000], [ec.co2_LB_CCF], s=34, marker="s", facecolor="black", edgecolor="black", zorder=8)
        ax.scatter([tie.cost_total / 1000], [tie.co2_LB_CCF], s=34, marker="^", facecolor="white", edgecolor="black", lw=1.0, zorder=8)
        ax.scatter([ek.cost_total / 1000], [ek.co2_LB_CCF], s=34, marker="o", facecolor="white", edgecolor="black", lw=1.0, zorder=8)
        ax.scatter([ref.cost_total / 1000], [ref.co2_LB_CCF], s=34, marker="D", facecolor="white", edgecolor="black", lw=1.0, zorder=8)
        ax.annotate(f"Cost-efficient endpoint\n{ec.region}, {ec.co2_LB_CCF:.1f} kg", (ec.cost_total / 1000, ec.co2_LB_CCF),
                    xytext=(ec.cost_total / 1000 + 2.2, ec.co2_LB_CCF + 28), fontsize=S, bbox=BOX, arrowprops=dict(arrowstyle="-", lw=0.5, color="0.2"))
        ax.annotate(f"Same cost, {tie.region}\n{tie.co2_LB_CCF:.1f} kg", (tie.cost_total / 1000, tie.co2_LB_CCF),
                    xytext=(tie.cost_total / 1000 + 1.0, tie.co2_LB_CCF + 62), fontsize=S, bbox=BOX, arrowprops=dict(arrowstyle="-", lw=0.5, color="0.2"))
        ax.annotate(f"Carbon-efficient endpoint\n{ek.region}, {ek.co2_LB_CCF:.1f} kg,\n+{hh.premium_eff_pct:.1f}% cost", (ek.cost_total / 1000, ek.co2_LB_CCF),
                    xytext=(ek.cost_total / 1000 + 3.0, ek.co2_LB_CCF + 8), fontsize=S, bbox=BOX, arrowprops=dict(arrowstyle="-", lw=0.5, color="0.2"))
        ax.annotate("Illustrative reference design", (ref.cost_total / 1000, ref.co2_LB_CCF), xytext=(ref.cost_total / 1000 - 6.5, ref.co2_LB_CCF + 35),
                    fontsize=S, bbox=BOX, arrowprops=dict(arrowstyle="-", lw=0.5, color="0.2"))
        ax.set_xlabel("Annual cost (thousand USD)")
        ax.text(-0.02, 1.02, letter, transform=ax.transAxes, fontsize=B + 2, fontweight="bold", va="bottom", ha="right")
        ax.text(0.98, 0.98, ("Multi-AZ database required" if av == "HA" else "Availability unconstrained") + f"\n{len(d):,} feasible designs",
                transform=ax.transAxes, ha="right", va="top", fontsize=S, bbox=BOX)
    axes[0].set_ylabel("Annual carbon, location-based CCF (kgCO$_2$e)")
    hnd = [Line2D([], [], marker=MARKERS[i], color=cols[r], ls="", ms=4) for i, r in enumerate(regs)]
    lab = [f"{r} ({ef[r]*1000:.0f} g/kWh)" for r in regs]
    hnd += [Line2D([], [], color="black", marker="o", ms=3, lw=1.1)]; lab += ["Pareto front"]
    fig.legend(hnd, lab, loc="outside lower center", ncol=4, columnspacing=1.0, handletextpad=0.3, fontsize=S)
    save(fig, os.path.join(out, "fig1_pareto"))


def fig2(root, out):
    style()
    R = os.path.join(root, "results")
    lr = pd.read_csv(os.path.join(R, "lever_robustness.csv"))
    lr = lr[(lr.tag == "USE|150|ANY") & (lr.n_pairs > 0)].copy()
    lr["corder"] = lr["class"].map({c: i for i, c in enumerate(CLASS_ORDER)})
    lr = lr.sort_values(["corder", "carbon_median_pct_LB_CCF"]).reset_index(drop=True)
    # y positions with gaps between classes
    ys, y, prev, heads = [], 0.0, None, []
    for c in lr["class"]:
        if c != prev:
            if prev is not None:
                y += 0.9
            heads.append((y, c)); y += 0.9; prev = c
        ys.append(y); y += 1.0
    ys = -np.array(ys)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 0.27 * len(lr) + 0.27 * len(heads) * 1.8 + 1.4), sharey=True, layout="constrained",
                                 gridspec_kw=dict(width_ratios=[1, 1.45]))
    a1.errorbar(lr.cost_median_pct, ys, xerr=[lr.cost_median_pct - lr.cost_p05_pct, lr.cost_p95_pct - lr.cost_median_pct], fmt="o", color="black",
                ms=3.2, lw=0.7, capsize=0)
    a1.axvline(0, color="0.55", lw=0.6, zorder=0)
    a1.set_yticks(ys); a1.set_yticklabels(lr.label)
    for yy, c in heads:
        a1.text(-0.02, -yy + 0.05, CLASS_SHORT[c], transform=a1.get_yaxis_transform(), ha="right", va="bottom", fontsize=S, fontweight="bold")
    a1.set_xlabel("Cost change (%)\nmedian, 5th-95th percentile")
    hgt = 0.36
    a2.barh(ys + hgt / 2, lr.op_contrib_median_pp_LB_CCF, height=hgt, color="0.25", edgecolor="black", lw=0.4, label="Operational electricity (median, pp)")
    a2.barh(ys - hgt / 2, lr.emb_contrib_median_pp_LB_CCF, height=hgt, color="white", edgecolor="black", hatch="////", lw=0.4,
            label="Allocated embodied (median, pp)")
    a2.scatter(lr.carbon_median_pct_LB_CCF, ys, marker="|", s=90, color="black", zorder=5, label="Whole-life change, primary (median, %)")
    a2.scatter(lr.carbon_median_pct_LB_BZ, ys, marker="s", s=12, facecolor="0.6", edgecolor="black", lw=0.4, zorder=5, label="Whole-life, Boavizta (median, %)")
    a2.scatter(lr.carbon_median_pct_MB_AMZ, ys, marker="x", s=14, color="0.35", zorder=5, label="Whole-life, all-matched market-based limit (median, %)")
    a2.axvline(0, color="0.55", lw=0.6, zorder=0)
    a2.set_xlabel("Carbon change (%)\nbars: operational / embodied contributions (pp)")
    fig.legend(*a2.get_legend_handles_labels(), loc="outside lower center", ncol=2, fontsize=S)
    save(fig, os.path.join(out, "fig2_levers"))


def figS_cdn(root, out):
    style()
    R = os.path.join(root, "results")
    cp = pd.read_parquet(os.path.join(R, "cdn_pairs_USE150.parquet"))
    fp = pd.read_csv(os.path.join(R, "cdn_omitted_footprint.csv"))
    fig, ax = plt.subplots(figsize=(6.0, 3.6), layout="constrained")
    x = cp[cp.avail == "ANY"].d_carbon_kg
    bins = np.logspace(np.log10(max(x.min(), 1e-3)), np.log10(max(x.max(), fp.added_kg_per_cdn_design.max()) * 1.2), 60)
    ax.hist(x, bins=bins, color="0.6", edgecolor="black", lw=0.3)
    ax.set_xscale("log")
    f = fp[(fp.scenario == "USE") & (fp.avail == "ANY")]
    ls = {"sens_0.20kg": ":", "I0_ccf_networking_x0.1": "--", "I1_ccf_networking": "-.", "I2_carbon_trust_fixed_network_2020": "-"}
    nm = {"sens_0.20kg": "0.20 kg (just above break-even at optimum)", "I0_ccf_networking_x0.1": "0.1 x CCF networking coefficient",
          "I1_ccf_networking": "CCF networking coefficient (0.001 kWh/GB)", "I2_carbon_trust_fixed_network_2020": "Fixed network 2020 (0.0065 kWh/GB)"}
    for r in f.itertuples():
        if r.case in ls:
            ax.axvline(r.added_kg_per_cdn_design, color="black", ls=ls[r.case], lw=0.9, label=f"{nm[r.case]}: {r.added_kg_per_cdn_design:.2f} kg")
    ax.set_xlabel("Modelled saving from enabling the CDN\n= break-even omitted footprint (kgCO$_2$e/yr, log scale)")
    ax.set_ylabel("Matched design pairs")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=2, fontsize=S - 0.5)
    save(fig, os.path.join(out, "figS_cdn_breakeven"))


def figS_processor(root, out):
    style()
    R = os.path.join(root, "results")
    s = pd.read_csv(os.path.join(R, "processor_surface.csv"))
    nm = {"V1_ccf_default": "CCF default (host-vCPU allocation, memory rule on)", "V2_no_memory_rule": "Memory rule off",
          "V3_hostvcpu_equalised_128": "Host vCPU equalised (128)",
          "V5_boavizta_embodied": "Boavizta embodied", "V6_operational_only": "Operational only", "V7_no_memory_rule_operational_only": "Operational only, memory rule off"}
    lsd = ["-", "--", "-.", ":", (0, (8, 2)), (0, (1, 3))]
    grey = ["black", "0.25", "0.4", "0.15", "0.5", "0.35"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True, layout="constrained")
    for ax, u, letter in [(axes[0], 0.3, "a"), (axes[1], 0.6, "b")]:
        for i, (vn, lab) in enumerate(nm.items()):
            x = s[(s.variant == vn) & (s.perf_graviton == 1.0) & np.isclose(s.utilisation, u)].sort_values("grid_kg_per_kwh")
            ax.plot(x.grid_kg_per_kwh, x.graviton_minus_intel_pct, ls=lsd[i], color=grey[i], lw=1.0, label=lab)
        lo = s[(s.variant == "V1_ccf_default") & (s.perf_graviton == 0.85) & np.isclose(s.utilisation, u)].sort_values("grid_kg_per_kwh")
        hi = s[(s.variant == "V1_ccf_default") & (s.perf_graviton == 1.2) & np.isclose(s.utilisation, u)].sort_values("grid_kg_per_kwh")
        ax.fill_between(lo.grid_kg_per_kwh, lo.graviton_minus_intel_pct, hi.graviton_minus_intel_pct, color="0.85", lw=0, zorder=0)
        ax.axhline(0, color="0.5", lw=0.6)
        ax.set_xlabel("Grid intensity (kgCO$_2$e/kWh)")
        ax.text(0.98, 0.97, f"Per-vCPU utilisation {int(u*100)}%", transform=ax.transAxes, ha="right", va="top", fontsize=S)
        ax.text(-0.02, 1.02, letter, transform=ax.transAxes, fontsize=B + 2, fontweight="bold", va="bottom", ha="right")
    axes[0].set_ylabel("Graviton2 vs Intel Ice Lake per\ndelivered vCPU-hour (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=2, fontsize=S)
    save(fig, os.path.join(out, "figS_processor_surface"))


def figS_mc(root, out):
    style()
    R = os.path.join(root, "results")
    mc = pd.read_parquet(os.path.join(R, "mc_headline_draws.parquet"))
    g = mc[(mc.scenario == "USE") & (mc.method == "LB_CCF")]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.9), layout="constrained")
    for av, col, hatch in [("HA", "0.35", None), ("ANY", "white", "////")]:
        x = g[g.avail == av]
        a1.hist(x.penalty_eff_pct, bins=30, color=col, edgecolor="black", hatch=hatch, lw=0.4, alpha=0.9,
                label="Multi-AZ required" if av == "HA" else "Availability unconstrained")
        a2.hist(x.premium_eff_pct, bins=30, color=col, edgecolor="black", hatch=hatch, lw=0.4, alpha=0.9)
    a1.set_xlabel("Carbon penalty of the cost-efficient endpoint (%)"); a1.set_ylabel("Draws")
    a2.set_xlabel("Cost premium of the carbon-efficient endpoint (%)")
    for a, l in ((a1, "a"), (a2, "b")):
        a.text(-0.02, 1.02, l, transform=a.transAxes, fontsize=B + 2, fontweight="bold", va="bottom", ha="right")
    a1.legend(loc="upper right")
    save(fig, os.path.join(out, "figS_mc_headline"))


def render_all(root=None, out=None):
    root = root or os.path.abspath(os.path.join(HERE, ".."))
    out = out or os.path.abspath(os.path.join(root, "..", "outputs", "figures"))
    os.makedirs(out, exist_ok=True)
    fig1(root, out); fig2(root, out); figS_cdn(root, out); figS_processor(root, out); figS_mc(root, out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=os.path.abspath(os.path.join(HERE, "..")), help="Path to design_model directory")
    ap.add_argument("--out-dir", default=os.path.abspath(os.path.join(HERE, "..", "..", "outputs", "figures")), help="Output directory for rendered PDF/PNG figures")
    args = ap.parse_args()
    written = render_all(args.root, args.out_dir)
    print("Figures written to", written)
