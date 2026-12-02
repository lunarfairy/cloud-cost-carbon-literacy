"""Reproduce Table 2 rank-correlation (Kendall tau_b) and untied pair-reversal shares
for US East users, 150 ms latency limit, Multi-AZ database required.

Usage:
    python design_model/code/compute_table2.py [path/to/design_space.parquet] [--out path/to/out.json]
"""
import argparse
import json
import os
import numpy as np
import pandas as pd
from scipy.stats import kendalltau

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PARQUET = os.path.abspath(os.path.join(HERE, "..", "results", "design_space.parquet"))


def ties(x):
    _, c = np.unique(x, return_counts=True)
    return int((c * (c - 1) // 2).sum())


def reversal(df, a, b):
    x = np.round(df[a].values, 6)
    y = np.round(df[b].values, 6)
    n = len(x)
    n0 = n * (n - 1) // 2
    n1, n2 = ties(x), ties(y)
    _, c = np.unique(np.array([f"{u}|{v}" for u, v in zip(x, y)]), return_counts=True)
    n3 = int((c * (c - 1) // 2).sum())
    tb = kendalltau(x, y, variant="b").statistic
    untied = n0 - n1 - n2 + n3
    nd = (untied - tb * np.sqrt((n0 - n1) * (n0 - n2))) / 2
    return round(float(tb), 6), round(float(nd / untied), 6)


def compute(parquet_path=DEFAULT_PARQUET):
    d = pd.read_parquet(parquet_path)
    h = d[(d.scenario == "USE") & d.available & d.cap_feasible & d.lat_ok_150 & d.ha_ok]
    out = {}
    for m in ["LB_G25", "LB_BZ", "MB_AMZ", "MB_RES_ALL"]:
        tb, rev = reversal(h, "co2_LB_CCF", "co2_" + m)
        out[f"HA.USE.150.LB_CCF~{m}"] = {"tau_b": tb, "reversal_share_untied": rev}
    tb_c, rev_c = reversal(h, "cost_total", "co2_LB_CCF")
    out["HA.USE.150.cost~LB_CCF"] = {"tau_b": tb_c, "reversal_share_untied": rev_c}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("parquet", nargs="?", default=DEFAULT_PARQUET, help="Path to design_space.parquet")
    ap.add_argument("--out", help="Optional path to write JSON summary")
    args = ap.parse_args()
    res = compute(args.parquet)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
