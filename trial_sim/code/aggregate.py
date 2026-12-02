"""Aggregate simulation shard output into ADEMP performance measures (Morris, White & Crowther 2019).

Per cell (family, variant, scenario, allocation, ICC, theta, J, contrast, outcome, method):
rejection rate (two-sided alpha 0.05; and 'directional' = rejection with the estimate in the
hypothesised direction, negative for Y, Ypn and logG), bias against the population truth,
empirical and model SE, 95% CI coverage, Monte Carlo SEs, mean estimated ICC, mean N.
Holm (3-arm families, LMM, outcome Y): H1 = B - A, H2 = C - A; smaller p vs 0.025, larger vs
0.05; a hypothesis counts as supported only with a negative estimate.
theta80: uptake at which Holm power reaches 0.80, by linear interpolation of probit(power)
against theta over {0, low, mid, high} (NaN if outside the simulated range).
Outputs: results/trial_results.csv, results/holm.csv, results/theta80.csv
"""
import glob, json, os, sys
import numpy as np
import pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, '..', 'results')
ARMS = {'B-A': ('B', 'A'), 'C-A': ('C', 'A'), 'C-B': ('C', 'B')}
NEG = {'Y', 'Ypn', 'logG'}
KEYS = ['fam', 'var', 'scenario', 'alloc', 'icc_target', 'theta', 'J']


def truth_table():
    t = pd.DataFrame(json.load(open(os.path.join(RES, 'truth.json')))['rows'])
    T = {}
    for r in t.itertuples():
        T[(r.scen, r.fam, round(r.var, 3), round(r.icc, 3), r.arm, round(r.theta, 4), r.outcome)] = r
    return T


def arm_truth(T, fam, var, scen, icc, arm, th, oc):
    if th == 0 and arm != 'A':
        arm = 'A'
    th = 0.0 if arm == 'A' else th
    if fam in (0, 1, 4, 8):
        k = ('USE', 0, 0.0, icc, arm, th, oc)
    elif fam == 2:
        k = ('USE', 2, var, icc, arm, th, oc)
    elif fam == 3:
        k = ('USE', 3, var, icc, arm, th, oc) if arm == 'C' else ('USE', 0, 0.0, icc, arm, th, oc)
    elif fam == 5:
        if var != 1.0:
            return None
        k = ('USE', 5, 1.0, icc, arm, th, oc)
    elif fam == 6:
        k = ('USE', 6, 0.0, icc, arm, th, oc)
    elif fam == 7:
        k = ('WEU', 7, 0.0, icc, arm, th, oc)
    return T.get((k[0], k[1], round(k[2], 3), round(k[3], 3), k[4], round(k[5], 4), k[6]))


def main():
    os.makedirs(RES, exist_ok=True)
    T = truth_table()
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(RES, 'shards', 'shard_*.parquet')))])
    d['var'] = d['var'].round(3); d['theta'] = d.theta.round(4); d['icc_target'] = d.icc_target.round(3)
    cell = d[KEYS + ['contrast', 'outcome']].drop_duplicates()
    tr = {}
    for r in cell.itertuples(index=False):
        a1, a0 = ARMS[r.contrast]
        x1 = arm_truth(T, r.fam, r.var, r.scenario, r.icc_target, a1, r.theta, r.outcome)
        x0 = arm_truth(T, r.fam, r.var, r.scenario, r.icc_target, a0, r.theta, r.outcome)
        tr[tuple(r)] = (np.nan if (x1 is None or x0 is None) else x1.mean - x0.mean,
                        np.nan if x0 is None else np.sqrt(x0.var_total))
    kk = list(zip(*[d[c] for c in KEYS + ['contrast', 'outcome']]))
    d['true'] = [tr[k][0] for k in kk]
    d['sd_ref'] = [tr[k][1] for k in kk]
    d['pval'] = 2 * stats.t.sf(np.abs(d.est / d.se), d.df)
    d['rej'] = (d.pval < 0.05).astype(float)
    neg = d.outcome.isin(NEG)
    d['rej_dir'] = ((d.pval < 0.05) & np.where(neg, d.est < 0, d.est > 0)).astype(float)
    tc = stats.t.ppf(0.975, d.df)
    d['cov'] = (np.abs(d.est - d.true) <= tc * d.se).astype(float)
    g = d.groupby(KEYS + ['contrast', 'outcome', 'method'])
    s = g.agg(n_rep=('est', 'size'), J_units=('J_units', 'first'), true=('true', 'first'),
              sd_armref=('sd_ref', 'first'), mean_est=('est', 'mean'), emp_se=('est', 'std'),
              mean_se=('se', 'mean'), rej=('rej', 'mean'), rej_dir=('rej_dir', 'mean'), cov=('cov', 'mean'),
              icc_hat=('icc_hat', 'mean'), mean_N=('N', 'mean'), mean_df=('df', 'mean'),
              clipfrac=('clipfrac', 'mean')).reset_index()
    s['bias'] = s.mean_est - s.true
    s['bias_mcse'] = s.emp_se / np.sqrt(s.n_rep)
    s['rej_mcse'] = np.sqrt(s.rej * (1 - s.rej) / s.n_rep)
    s['cov_mcse'] = np.sqrt(s['cov'] * (1 - s['cov']) / s.n_rep)
    s['rel_se_err'] = s.mean_se / s.emp_se - 1
    s['true_sd_units'] = s.true / s.sd_armref
    s['true_pct'] = 100 * (np.exp(s.true) - 1)
    s.loc[~s.outcome.isin(['Y', 'Ypn', 'logG', 'logC']), 'true_pct'] = np.nan
    s.to_csv(os.path.join(RES, 'trial_results.csv'), index=False, lineterminator='\n')

    # Holm across H1 and H2 (3-arm families, LMM, Y)
    h = d[(d.alloc == '3arm') & (d.outcome == 'Y') & (d.method == 'lmm') & d.contrast.isin(['B-A', 'C-A'])]
    w = h.pivot_table(index=KEYS + ['rep'], columns='contrast', values=['pval', 'est']).reset_index()
    w.columns = [a if not b else f'{a}_{b}' for a, b in w.columns]
    pB, pC = w['pval_B-A'], w['pval_C-A']; eB, eC = w['est_B-A'], w['est_C-A']
    pmin = np.minimum(pB, pC); pmax = np.maximum(pB, pC)
    first = pmin < 0.025; second = first & (pmax < 0.05)
    rB = np.where(pB <= pC, first, second); rC = np.where(pC < pB, first, second)
    w['H1'] = rB & (eB < 0); w['H2'] = rC & (eC < 0)
    w['both'] = w.H1 & w.H2; w['any'] = w.H1 | w.H2
    w['fwer_any_rej'] = rB | rC
    hs = w.groupby(KEYS)[['H1', 'H2', 'both', 'any', 'fwer_any_rej']].mean().reset_index()
    hs['n_rep'] = w.groupby(KEYS).size().to_numpy()
    for c in ['H1', 'H2', 'both', 'any']:
        hs[c + '_mcse'] = np.sqrt(hs[c] * (1 - hs[c]) / hs.n_rep)
    hs.to_csv(os.path.join(RES, 'holm.csv'), index=False, lineterminator='\n')

    # theta80 (MAIN)
    rows = []
    z8 = stats.norm.ppf(0.8)
    m = hs[hs.fam == 0]
    for (icc, J), gg in m.groupby(['icc_target', 'J']):
        gg = gg.sort_values('theta')
        for c in ['H1', 'H2', 'both']:
            x = gg.theta.to_numpy(); z = stats.norm.ppf(np.clip(gg[c].to_numpy(), 1e-4, 1 - 1e-4))
            val = np.nan
            for i in range(len(x) - 1):
                if z[i] <= z8 <= z[i + 1]:
                    val = x[i] + (z8 - z[i]) * (x[i + 1] - x[i]) / (z[i + 1] - z[i]); break
            rows.append(dict(icc_target=icc, J=J, hypothesis=c, theta80=val))
    fb = s[(s.fam == 1) & (s.outcome == 'Y') & (s.method == 'lmm')]
    for (icc, J), gg in fb.groupby(['icc_target', 'J']):
        gg = gg.sort_values('theta')
        x = gg.theta.to_numpy(); z = stats.norm.ppf(np.clip(gg.rej_dir.to_numpy(), 1e-4, 1 - 1e-4))
        val = np.nan
        for i in range(len(x) - 1):
            if z[i] <= z8 <= z[i + 1]:
                val = x[i] + (z8 - z[i]) * (x[i + 1] - x[i]) / (z[i + 1] - z[i]); break
        rows.append(dict(icc_target=icc, J=J, hypothesis='fallback_C-A', theta80=val))
    pd.DataFrame(rows).to_csv(os.path.join(RES, 'theta80.csv'), index=False, lineterminator='\n')
    print('aggregated', len(d), 'rows;', len(s), 'cells')


if __name__ == '__main__':
    main()
