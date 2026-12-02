"""Simulation-based cluster power for H3 (binary transfer-task endpoint: carbon-integrated
relational reasoning, SOLO >= 3 with carbon as one of the linked criteria).
Usage: python h3_sim.py SHARD NSHARDS  ->  results/h3_shards/h3_<k>.csv ; python h3_sim.py merge

Data-generating mechanism (per replication):
  * J randomisation units (3 arms A:B:C, or the 2-arm A:C fallback), sizes Gamma(mean 22.5,
    CV 0.3) clipped [8, 45]. The transfer task is completed INDIVIDUALLY by every student, so team
    submissions do not reduce the number of H3 observations.
  * True prevalence of the target reasoning: arm A p0; arm C p0 + delta; arm B p0 + delta/2
    (declared: half of C's gain). Cluster prevalence p_c ~ Beta with the arm mean and ICC rho
    (binary-scale ICC equals rho exactly).
  * Missing rationales MCAR at rate m (non-response to the transfer task).
  * Coder misclassification at the binary threshold: P(code 1 | true 1) = sens,
    P(code 0 | true 0) = spec. The observed difference is attenuated by (sens + spec - 1).
Analysis: linear-probability random-intercept LMM (REML) on the observed 0/1 code with cell-means
coding, t on J - p df (risk-difference estimand), two-sided alpha 0.05 (also 0.025 reported).
Power counts rejections with an estimate in the hypothesised direction.
"""
import glob, itertools, os, sys, time
import numpy as np
import pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from unthrottle import unthrottle
import est

BASE_SEED = 20261201
P0 = [0.15, 0.25, 0.35, 0.50]
DELTA = [0.0, 0.08, 0.12, 0.16, 0.20]
ICC = [0.02, 0.05, 0.10, 0.15]
MISC = [(0.85, 0.85), (0.90, 0.90), (0.95, 0.95), (0.85, 0.95), (0.95, 0.85)]
MISS = [0.10, 0.20]
JS3 = [30, 45, 60, 90, 120]
JS2 = [20, 30, 45, 60, 90, 120]
M_BAR, CV, N_MIN, N_MAX = 22.5, 0.3, 8, 45
RES = os.path.join(HERE, '..', 'results')


def cells():
    out = []
    for (pi, p0), (di, d), (ii, rho), (si, sesp), (mi, m), J in itertools.product(
            enumerate(P0), enumerate(DELTA), enumerate(ICC), enumerate(MISC), enumerate(MISS), JS3):
        if d == 0 and si != 1:
            continue
        out.append(dict(alloc='3arm', pi=pi, p0=p0, di=di, delta=d, ii=ii, icc=rho, si=si,
                        sens=sesp[0], spec=sesp[1], mi=mi, miss=m, J=J, R=2000 if d == 0 else 1000))
    for (pi, p0), (di, d), (ii, rho), J in itertools.product(enumerate(P0), enumerate(DELTA), enumerate(ICC), JS2):
        out.append(dict(alloc='2armAC', pi=pi, p0=p0, di=di, delta=d, ii=ii, icc=rho, si=1, sens=0.9,
                        spec=0.9, mi=0, miss=0.10, J=J, R=2000 if d == 0 else 1000))
    return out


def beta_draw(rng, mean, rho, size):
    if rho <= 0:
        return np.full(size, mean)
    s = (1 - rho) / rho
    return rng.beta(mean * s, (1 - mean) * s, size)


def run_cell(c):
    arms = 3 if c['alloc'] == '3arm' else 2
    pa = [c['p0'], c['p0'] + c['delta'] / 2, c['p0'] + c['delta']] if arms == 3 else [c['p0'], c['p0'] + c['delta']]
    C = [[-1, 0, 1], [0, -1, 1]] if arms == 3 else [[-1, 1]]
    att = c['sens'] + c['spec'] - 1
    true_obs = [att * c['delta'], att * c['delta'] / 2] if arms == 3 else [att * c['delta']]
    k = 1 / CV ** 2
    res = []
    for rep in range(c['R']):
        rng = np.random.default_rng(np.random.SeedSequence(
            [BASE_SEED, 0 if arms == 3 else 1, c['pi'], c['di'], c['ii'], c['si'], c['mi'], c['J'], rep]))
        J = c['J']
        n = np.clip(np.rint(rng.gamma(k, M_BAR / k, J)), N_MIN, N_MAX).astype(int)
        arm = rng.permutation(np.arange(J) % arms)
        pc = np.empty(J)
        for a in range(arms):
            m = arm == a
            pc[m] = beta_draw(rng, pa[a], c['icc'], m.sum())
        nobs = rng.binomial(n, 1 - c['miss'])
        nobs = np.maximum(nobs, 1)
        tp = rng.binomial(nobs, pc)
        pos = rng.binomial(tp, c['sens']) + rng.binomial(nobs - tp, 1 - c['spec'])
        yb = pos / nobs
        Wt = nobs * yb * (1 - yb)
        out, _ = est.contrast_all(nobs.astype(float), yb, Wt, arm, arms, C)
        row = [rep]
        for (e, s, df) in out['lmm']:
            row += [e, s, df]
        res.append(row)
    names = ['C-A', 'C-B'] if arms == 3 else ['C-A']
    R = np.array(res)
    agg = []
    for j, nm in enumerate(names):
        e, s, df = R[:, 1 + 3 * j], R[:, 2 + 3 * j], R[:, 3 + 3 * j]
        p = 2 * stats.t.sf(np.abs(e / s), df)
        tc = stats.t.ppf(0.975, df)
        agg.append(dict(c, contrast=nm, n_rep=len(e), true_latent=(c['delta'] if j == 0 else c['delta'] / 2),
                        true_observed=true_obs[j], mean_est=e.mean(), emp_se=e.std(ddof=1), mean_se=s.mean(),
                        rej05=np.mean((p < 0.05) & (e > 0)), rej05_any=np.mean(p < 0.05),
                        rej025=np.mean((p < 0.025) & (e > 0)),
                        cov=np.mean(np.abs(e - true_obs[j]) <= tc * s), df=df.mean()))
    return agg


def main_shard(k, K):
    unthrottle()
    cs = cells()
    cs.sort(key=lambda c: -c['R'] * c['J'])
    mine = cs[k::K]
    rows = []; t0 = time.time()
    for i, c in enumerate(mine):
        rows += run_cell(c)
        if i % 100 == 0:
            print(k, i, len(mine), round(time.time() - t0, 1), flush=True)
    os.makedirs(os.path.join(RES, 'h3_shards'), exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(RES, 'h3_shards', f'h3_{k:02d}.csv'), index=False, lineterminator='\n')
    print('done', k, time.time() - t0, flush=True)


def merge():
    os.makedirs(RES, exist_ok=True)
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(RES, 'h3_shards', 'h3_*.csv')))])
    d = d.sort_values(['alloc', 'contrast', 'p0', 'delta', 'icc', 'sens', 'spec', 'miss', 'J'])
    d['rej05_mcse'] = np.sqrt(d.rej05 * (1 - d.rej05) / d.n_rep)
    d.to_csv(os.path.join(RES, 'h3_power.csv'), index=False, lineterminator='\n')
    print('h3 cells', len(d))


if __name__ == '__main__':
    if sys.argv[1] == 'merge':
        merge()
    else:
        main_shard(int(sys.argv[1]), int(sys.argv[2]))
