"""Estimators of an arm contrast in a cluster-randomised trial with cluster-level treatment.

All four methods are computed from cluster summaries (n_j, ybar_j, within-cluster SS W_j,
arm a_j) with cell-means coding (one mean per arm, p = number of arms):
  lmm    random-intercept LMM fitted by REML (profile over lambda = s2_u / s2_e, boundary
         lambda = 0 allowed); GLS contrast; t reference with J - p df (between-within df).
  cmt    cluster-level means t-test: unweighted means of cluster means, pooled variance,
         J - p df.
  cr2    OLS (individual-level arm means) with the CR2 cluster-robust variance
         (Bell & McCaffrey 2002; Pustejovsky & Tipton 2018) and Bell-McCaffrey df
         under a working identity covariance (as clubSandwich 'Satterthwaite' for lm).
  ols    naive OLS ignoring clustering; N - p df.
"""
import numpy as np
from scipy import stats
from scipy.optimize import minimize_scalar

METHODS = ['lmm', 'cmt', 'cr2', 'ols']


def summaries(y, cl, J):
    n = np.bincount(cl, minlength=J).astype(float)
    s = np.bincount(cl, weights=y, minlength=J)
    yb = s / n
    W = np.bincount(cl, weights=(y - yb[cl]) ** 2, minlength=J)
    return n, yb, W


def _reml_obj(loglam, n, yb, Wsum, arm, p, N):
    lam = np.exp(loglam) if loglam > -30 else 0.0
    d = n / (1 + n * lam)
    sd = np.bincount(arm, weights=d, minlength=p)
    beta = np.bincount(arm, weights=d * yb, minlength=p) / sd
    Q = Wsum + np.sum(d * (yb - beta[arm]) ** 2)
    s2 = Q / (N - p)
    return (N - p) * np.log(s2) + np.sum(np.log1p(n * lam)) + np.sum(np.log(sd)), beta, sd, s2


def lmm_fit(n, yb, W, arm, p):
    N = n.sum(); Wsum = W.sum()
    r = minimize_scalar(lambda t: _reml_obj(t, n, yb, Wsum, arm, p, N)[0],
                        bounds=(-12, 6), method='bounded', options={'xatol': 1e-6})
    f0 = _reml_obj(-np.inf, n, yb, Wsum, arm, p, N)[0]
    loglam = r.x if r.fun < f0 else -np.inf
    _, beta, sd, s2 = _reml_obj(loglam, n, yb, Wsum, arm, p, N)
    lam = np.exp(loglam) if np.isfinite(loglam) else 0.0
    return beta, s2 / sd, s2, lam          # beta, var(beta_a) (diagonal), s2_e, lambda


def contrast_all(n, yb, W, arm, p, contrasts, alpha=0.05):
    """contrasts: list of length-p vectors. Returns dict method -> list of (est, se, df)."""
    J = len(n); N = n.sum()
    out = {m: [] for m in METHODS}
    # LMM
    beta, vb, s2e, lam = lmm_fit(n, yb, W, arm, p)
    # cluster means t-test
    Ja = np.bincount(arm, minlength=p).astype(float)
    mc = np.bincount(arm, weights=yb, minlength=p) / Ja
    s2c = np.sum((yb - mc[arm]) ** 2) / (J - p)
    # OLS
    Na = np.bincount(arm, weights=n, minlength=p)
    mo = np.bincount(arm, weights=n * yb, minlength=p) / Na
    s2o = (W.sum() + np.sum(n * (yb - mo[arm]) ** 2)) / (N - p)
    ej = n * (yb - mo[arm])                       # cluster residual sums
    adj = 1.0 - n / Na[arm]                       # 1 - n_j h_jj
    for c in contrasts:
        c = np.asarray(c, float)
        out['lmm'].append((c @ beta, np.sqrt(np.sum(c ** 2 * vb)), J - p))
        out['cmt'].append((c @ mc, np.sqrt(s2c * np.sum(c ** 2 / Ja)), J - p))
        out['ols'].append((c @ mo, np.sqrt(s2o * np.sum(c ** 2 / Na)), N - p))
        sj = (c[arm] / Na[arm]) / np.sqrt(adj)
        V = np.sum(sj ** 2 * ej ** 2)
        a = sj ** 2 * n; b = sj * n
        trG = 0.0; trG2 = 0.0
        for k in range(p):
            m = arm == k
            if c[k] == 0:
                continue
            ak, bk = a[m], b[m]
            Bk = np.sum(bk ** 2) / Na[k]
            trG += ak.sum() - Bk
            trG2 += np.sum(ak ** 2) - 2 * np.sum(ak * bk ** 2) / Na[k] + Bk ** 2
        out['cr2'].append((c @ mo, np.sqrt(V), trG ** 2 / trG2))
    return out, dict(lam=lam, s2e=s2e)


def anova_icc(n, yb, W, arm, p):
    """One-way ANOVA ICC estimator with arm as a fixed effect (moment estimator, may be < 0)."""
    J = len(n); N = n.sum()
    Na = np.bincount(arm, weights=n, minlength=p)
    mo = np.bincount(arm, weights=n * yb, minlength=p) / Na
    msw = W.sum() / (N - J)
    msb = np.sum(n * (yb - mo[arm]) ** 2) / (J - p)
    n0 = (N - np.sum(np.bincount(arm, weights=n ** 2, minlength=p) / Na)) / (J - p)
    s2b = (msb - msw) / n0
    return s2b / (s2b + msw)
