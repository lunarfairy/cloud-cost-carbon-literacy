"""Validate the two-stage group sampler (region x AZ, with breach offsets) against exact
Gumbel-max sampling over all 127,440 designs at off-grid carbon weights.
For 6 settings (arms A and B at theta 0.4662 x 3 weights, random cluster region preference):
  (a) exact analytic E[Y] at continuous w vs at the nearest grid point;
  (b) 5,000 exact Gumbel-max draws vs 50,000 sampler draws: z for mean Y, KS on Y, chi-square on
      the group (region x AZ) distribution, and the compliance share;
Output: results/validate_sampler.json
"""
import json, os, sys
import numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from unthrottle import unthrottle
import model
from sim import load_cal


def main():
    os.makedirs(os.path.join(HERE, '..', 'results'), exist_ok=True)
    unthrottle()
    cal = load_cal(); cfg = cal['cfg']
    sp = model.load_space('USE', cfg=cfg)
    rng = np.random.default_rng(20261131)
    sr = cal['sd_r']['0.1']; rows = []
    for arm, th in [('A', 0.0), ('B', 0.4662)]:
        S = model.signal(sp, arm, th, cfg)
        tab = model.tables(sp, S, cfg)
        for w in [0.37, 1.2313, 2.71]:
            eta = model.eta_base(sp, cfg) + sr * rng.standard_normal(len(sp['regions']))
            ed = model.eta_design(sp, eta)
            v = model.util(sp, S, w, cfg) + ed
            ex_p = np.exp(v - v.max()); ex_p /= ex_p.sum()
            wg = round(w / cfg['W_STEP']) * cfg['W_STEP']
            vg = model.util(sp, S, wg, cfg) + ed
            gr_p = np.exp(vg - vg.max()); gr_p /= gr_p.sum()
            ex = np.concatenate([np.argmax(v[None, :] + rng.gumbel(size=(250, len(v))), 1) for _ in range(20)])
            sm = model.sample(sp, tab, np.full(50000, w), np.tile(eta, (50000, 1)), rng, cfg)
            Ye, Ys = sp['Y'][ex], sp['Y'][sm]
            G = len(sp['groups'])
            ce = np.bincount(sp['gid'][ex], minlength=G); cs = np.bincount(sp['gid'][sm], minlength=G)
            keep = (ce + cs) > 0
            chi = stats.chi2_contingency(np.vstack([ce[keep], cs[keep]]))
            rows.append(dict(arm=arm, theta=th, w=w, w_grid=wg,
                             EY_exact_cont=float(ex_p @ sp['Y']), EY_exact_grid=float(gr_p @ sp['Y']),
                             mean_Y_gumbel=float(Ye.mean()), mean_Y_sampler=float(Ys.mean()),
                             z_mean_diff=float((Ye.mean() - Ys.mean()) / np.sqrt(Ye.var() / len(Ye) + Ys.var() / len(Ys))),
                             ks_p=float(stats.ks_2samp(Ye, Ys).pvalue), chi2_group_p=float(chi.pvalue),
                             comply_exact=float(ex_p @ sp['comply']), comply_sampler=float(sp['comply'][sm].mean())))
            print(rows[-1], flush=True)
    out = dict(rows=rows,
               max_abs_grid_discretisation_EY=max(abs(r['EY_exact_cont'] - r['EY_exact_grid']) for r in rows),
               max_abs_z_gumbel_vs_sampler=max(abs(r['z_mean_diff']) for r in rows),
               min_ks_p=min(r['ks_p'] for r in rows), min_chi2_group_p=min(r['chi2_group_p'] for r in rows),
               max_abs_comply_diff=max(abs(r['comply_exact'] - r['comply_sampler']) for r in rows),
               n_gumbel=5000, n_sampler=50000)
    with open(os.path.join(HERE, '..', 'results', 'validate_sampler.json'), 'w', newline='\n') as f:
        json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
