"""Validate the summary-statistic estimators against independent implementations:
  * LMM REML vs statsmodels MixedLM (REML) on random unbalanced data sets;
  * CR2 variance and Bell-McCaffrey df vs a brute-force matrix implementation
    (A_j = (I - H_jj)^(-1/2) by eigendecomposition; df from the Gram matrix of q_j vectors).
Output: results/validate_est.json
"""
import json, os, sys, warnings
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import est
import statsmodels.formula.api as smf
import pandas as pd


def brute_cr2(y, cl, arm_j, p, c):
    J = len(arm_j); N = len(y)
    X = np.zeros((N, p)); X[np.arange(N), arm_j[cl]] = 1
    XtXi = np.linalg.inv(X.T @ X); beta = XtXi @ X.T @ y; e = y - X @ beta
    H = X @ XtXi @ X.T
    g = []; meat = 0
    for j in range(J):
        idx = np.where(cl == j)[0]
        Hjj = H[np.ix_(idx, idx)]
        ev, U = np.linalg.eigh(np.eye(len(idx)) - Hjj)
        Aj = U @ np.diag(ev ** -0.5) @ U.T
        gj = Aj @ X[idx] @ XtXi @ c
        g.append((idx, gj))
        meat += (gj @ e[idx]) ** 2
    IH = np.eye(N) - H
    Q = np.zeros((N, J))
    for j, (idx, gj) in enumerate(g):
        Q[:, j] = IH[:, idx] @ gj
    G = Q.T @ Q
    return c @ beta, np.sqrt(meat), np.trace(G) ** 2 / np.trace(G @ G)


def main():
    os.makedirs(os.path.join(HERE, '..', 'results'), exist_ok=True)
    rng = np.random.default_rng(7)
    rows = []
    for rep in range(12):
        p = 2 if rep % 2 == 0 else 3
        J = [8, 12, 20][rep % 3]
        n = np.maximum(3, rng.gamma(1 / 0.09, 22.5 * 0.09, J).round().astype(int))
        arm_j = rng.permutation(np.arange(J) % p)
        cl = np.repeat(np.arange(J), n)
        u = rng.normal(0, [0.0, 0.3][rep % 2 == 0 or rep > 6], J)
        y = 0.2 * (arm_j[cl] == 1) + u[cl] + rng.normal(0, 1, len(cl))
        nj, yb, W = est.summaries(y, cl, J)
        c = np.zeros(p); c[0] = -1; c[1] = 1
        out, aux = est.contrast_all(nj, yb, W, arm_j, p, [c])
        df = pd.DataFrame(dict(y=y, g=cl, a=pd.Categorical(arm_j[cl])))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            m = smf.mixedlm('y ~ C(a)', df, groups=df['g']).fit(reml=True)
        b_sm = m.params['C(a)[T.1]']; se_sm = m.bse['C(a)[T.1]']
        b2, se2, df2 = brute_cr2(y, cl, arm_j, p, c)
        # GLS SE (X' V^-1 X)^-1 at statsmodels' REML variance estimates (lme4/nlme convention)
        Xf = np.zeros((len(y), p)); Xf[np.arange(len(y)), arm_j[cl]] = 1
        V = m.scale * np.eye(len(y)) + float(m.cov_re.iloc[0, 0]) * (cl[:, None] == cl[None, :])
        se_gls = float(np.sqrt(c @ np.linalg.inv(Xf.T @ np.linalg.solve(V, Xf)) @ c))
        rows.append(dict(rep=rep, p=p, J=J, lmm_est=out['lmm'][0][0], sm_est=b_sm,
                         lmm_se=out['lmm'][0][1], sm_se=se_sm, gls_se=se_gls, lam=aux['lam'],
                         sm_lam=float(m.cov_re.iloc[0, 0] / m.scale),
                         cr2_se=out['cr2'][0][1], brute_se=se2, cr2_df=out['cr2'][0][2],
                         brute_df=df2, cr2_est=out['cr2'][0][0], brute_est=b2))
    r = pd.DataFrame(rows)
    summ = dict(
        max_abs_diff_lmm_est=float((r.lmm_est - r.sm_est).abs().max()),
        max_rel_diff_lmm_se=float(((r.lmm_se - r.sm_se) / r.sm_se).abs().max()),
        max_rel_diff_lmm_se_vs_gls_at_sm_variances=float(((r.lmm_se - r.gls_se) / r.gls_se).abs().max()),
        note_sm_se='statsmodels bse uses the joint Hessian incl. variance parameters; lme4/nlme and this code use (X\'V^-1X)^-1',
        max_abs_diff_cr2_est=float((r.cr2_est - r.brute_est).abs().max()),
        max_rel_diff_cr2_se=float(((r.cr2_se - r.brute_se) / r.brute_se).abs().max()),
        max_rel_diff_bm_df=float(((r.cr2_df - r.brute_df) / r.brute_df).abs().max()),
        n_datasets=len(r), rows=rows)
    with open(os.path.join(HERE, '..', 'results', 'validate_est.json'), 'w', newline='\n') as f:
        json.dump(summ, f, indent=1, default=float)
    print({k: v for k, v in summ.items() if k != 'rows'})


if __name__ == '__main__':
    main()
