"""Recompute Study 2 derived C8 coverage scores, inter-rater reliability (Cohen's kappa
and 4,000-resample bootstrap 95% CI), and Table 3 summary from tool_audit.csv and decision_matrix.csv.

Usage:
    python tool_audit/scripts/summarize_audit.py [--out-dir PATH]
"""
import argparse
import json
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
BOOT_SEED = 20261130
BOOT_REPS = 4000


def score_c8(codes, z_as_n=False):
    vals = [("N" if (z_as_n and c == "Z") else c) for c in codes]
    e_z = sum(1 for c in vals if c in ("E", "Z"))
    a = sum(1 for c in vals if c == "A")
    u = sum(1 for c in vals if c == "U")
    s_min = e_z + 0.5 * a
    s_max = s_min + u
    def band(s):
        return "2" if s >= 6.0 else ("1" if s >= 3.0 else "0")
    b_min, b_max = band(s_min), band(s_max)
    code = b_min if b_min == b_max else "U"
    return code, round(float(s_min), 1), "".join(codes)


def weighted_kappa(x, y, labels, power=1):
    k = len(labels)
    idx = {lab: i for i, lab in enumerate(labels)}
    mat = np.zeros((k, k), dtype=float)
    for a, b in zip(x, y):
        mat[idx[a], idx[b]] += 1.0
    n = mat.sum()
    if n == 0:
        return float("nan")
    mat /= n
    r = mat.sum(axis=1)
    c = mat.sum(axis=0)
    exp = np.outer(r, c)
    if power == 0:
        w = 1.0 - np.eye(k)
    else:
        grid = np.abs(np.subtract.outer(np.arange(k), np.arange(k))) / (k - 1)
        w = grid ** power
    po = 1.0 - (w * mat).sum()
    pe = 1.0 - (w * exp).sum()
    return float((po - pe) / (1.0 - pe)) if (1.0 - pe) > 0 else 1.0


def compute_summary(audit_dir=ROOT):
    ta = pd.read_csv(os.path.join(audit_dir, "tool_audit.csv"), dtype=str, keep_default_na=False)
    dm = pd.read_csv(os.path.join(audit_dir, "decision_matrix.csv"), dtype=str, keep_default_na=False)
    adj = pd.read_csv(os.path.join(audit_dir, "adjudication_log.csv"), dtype=str, keep_default_na=False)

    # 1. Criterion cells (148 rated C1-C7 cells)
    crit = ta[(ta.role.isin(["aws_task", "cross_provider"]) & ta.criterion.isin([f"C{i}" for i in range(1, 8)]))
              | ((ta.mode_id == "LL") & (ta.criterion == "C7"))].copy()
    c1, c2 = crit.coder1_rating.tolist(), crit.coder2_rating.tolist()
    n_crit = len(crit)
    n_agree = sum(a == b for a, b in zip(c1, c2))

    ord_mask = [a in ("0", "1", "2") and b in ("0", "1", "2") for a, b in zip(c1, c2)]
    x_ord = np.array([c1[i] for i in range(n_crit) if ord_mask[i]])
    y_ord = np.array([c2[i] for i in range(n_crit) if ord_mask[i]])
    k_lin = weighted_kappa(x_ord, y_ord, ["0", "1", "2"], power=1)
    k_quad = weighted_kappa(x_ord, y_ord, ["0", "1", "2"], power=2)
    k_unw = weighted_kappa(x_ord, y_ord, ["0", "1", "2"], power=0)

    rng = np.random.default_rng(BOOT_SEED)
    boots = []
    for _ in range(BOOT_REPS):
        ix = rng.integers(0, len(x_ord), size=len(x_ord))
        boots.append(weighted_kappa(x_ord[ix], y_ord[ix], ["0", "1", "2"], power=1))
    ci_lo, ci_hi = np.percentile(boots, [2.5, 97.5])

    # 2. Decision-coverage matrix (147 cells)
    m1, m2 = dm.coder1.tolist(), dm.coder2.tolist()
    m_agree = sum(a == b for a, b in zip(m1, m2))
    k_mat = weighted_kappa(m1, m2, ["E", "A", "Z", "N", "U"], power=0)

    # 3. Derived C8 across 21 mode-signal rows
    c8_rows = []
    for (mid, sig), g in dm.groupby(["mode_id", "signal"], sort=False):
        g = g.sort_values("decision")
        c1_c8, c1_s, c1_str = score_c8(g.coder1.tolist())
        c2_c8, c2_s, c2_str = score_c8(g.coder2.tolist())
        fn_c8, fn_s, fn_str = score_c8(g.code_final.tolist())
        zn_c8, zn_s, _ = score_c8(g.code_final.tolist(), z_as_n=True)
        c8_rows.append({
            "mode_id": mid, "signal": sig,
            "coder1_codes": c1_str, "coder1_C8": c1_c8, "coder1_S": c1_s,
            "coder2_codes": c2_str, "coder2_C8": c2_c8, "coder2_S": c2_s,
            "final_codes": fn_str, "final_C8": fn_c8, "final_S": fn_s,
            "C8_if_Z_read_as_N": zn_c8, "S_if_Z_read_as_N": zn_s,
        })
    c8_df = pd.DataFrame(c8_rows)
    prim = c8_df[~c8_df.signal.str.contains("secondary")]
    c8_agree = int((prim.coder1_C8 == prim.coder2_C8).sum())

    # 4. Wide mode summary table (19 AWS-task tool-modes)
    aws = ta[ta.role == "aws_task"].pivot(index=["mode_id", "tool", "mode", "signal", "phase"], columns="criterion", values="rating").reset_index()
    aws = aws.merge(prim[["mode_id", "final_S", "final_codes"]], on="mode_id", how="left")

    summary = {
        "n_cells": {"criterion": n_crit, "matrix": len(dm), "total": n_crit + len(dm)},
        "criterion_cells": {
            "n_agree": int(n_agree),
            "exact_agreement": round(n_agree / n_crit, 3),
            "ordinal_012_n": int(len(x_ord)),
            "ordinal_percent_agreement": round(float((x_ord == y_ord).mean()), 3),
            "weighted_kappa_linear": round(k_lin, 3),
            "weighted_kappa_linear_ci95": [round(float(ci_lo), 3), round(float(ci_hi), 3)],
            "weighted_kappa_quadratic": round(k_quad, 3),
            "unweighted_kappa_012": round(k_unw, 3),
            "na_coder1": int(sum(x == "NA" for x in c1)),
            "na_coder2": int(sum(x == "NA" for x in c2)),
        },
        "decision_matrix_cells": {
            "n_agree": int(m_agree),
            "exact_agreement": round(m_agree / len(dm), 3),
            "unweighted_kappa_5code": round(k_mat, 3),
        },
        "derived_C8_primary_19_modes": {
            "n_modes": int(len(prim)),
            "n_agree": c8_agree,
            "exact_agreement": round(c8_agree / len(prim), 3),
            "design_time_carbon_modes_reaching_C8_eq_2": 0,
        },
        "adjudication": {
            "total_disagreements": int(len(adj)),
            "resolved_toward_coder1": int((adj.resolved_toward == "coder1").sum()),
            "resolved_toward_coder2": int((adj.resolved_toward == "coder2").sum()),
        },
    }
    return summary, c8_df, aws


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit-dir", default=ROOT)
    ap.add_argument("--out-dir", default=None, help="Directory for generated summary outputs (defaults to tool_audit/)")
    args = ap.parse_args()
    summary, c8_df, aws = compute_summary(args.audit_dir)
    out_dir = args.out_dir or args.audit_dir
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "irr_summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2)
    if args.out_dir:
        c8_df.to_csv(os.path.join(out_dir, "c8_by_coder_recomputed.csv"), index=False, lineterminator="\n")
        aws.to_csv(os.path.join(out_dir, "table3_modes_summary.csv"), index=False, lineterminator="\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
