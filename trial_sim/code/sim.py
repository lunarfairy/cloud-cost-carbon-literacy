"""ADEMP simulation worker for the three-arm cluster-randomised trial design (one shard).
Usage: python sim.py SHARD NSHARDS [--quick]

Families (fam id, name):
  0 MAIN      USE, 3 arms A:B:C, ICC {0.05,0.10,0.20}, theta {0, low, mid, high}, J {30,45,60,90,120}
  1 FALLBACK  USE, 2 arms A:C (the protocol's contingency), same ICC/theta, J {20,30,45,60,90,120}
  2 AWARE     USE, 3 arms, ICC 0.10, common-lecture region awareness LAMBDA_A {0.15, 0.30} in all arms
  3 ATTEN     USE, 3 arms, ICC 0.10, arm-C attenuation C_ATTEN {0.6, 1.0} (base 0.8)
  4 TUTOR     USE, 3 arms, ICC 0.10, lab sections {60,90,120} merged in pairs under one tutor
              (randomisation units 30/45/60); tutor share of cluster variance TAU = 0.5
  5 TEAM      USE, 3 arms, ICC 0.10, share of units submitting team projects {0.5, 1.0}, team size 3
  6 WEAK      USE, 3 arms, ICC 0.10, weak brief compliance (arm-A breach targets 10% / 10%)
  7 WEU       Western-Europe users, 3 arms, ICC 0.10 (sd_r and H from the US-East calibration)
  8 EXTEND    USE, 3 arms, ICC {0.05, 0.10}, theta {mid, high}, J {180, 240, 360} (added after the
              main grid showed that 80% Holm power is not reached at J <= 120); null at J = 360, ICC 0.10
Replications: 2,000 per null cell, 1,000 per non-null cell, in chunks of 125. Every (cell, rep)
has its own seed SeedSequence([20261130, fam, scen, alloc, icc, theta, J, variant, rep]), so
results do not depend on sharding. Cluster sizes Gamma(mean 22.5, CV 0.3), clipped [8, 45].
Output: results/shards/shard_<k>.parquet
"""
import json, os, sys, time
from collections import OrderedDict
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from unthrottle import unthrottle
import model, est

BASE_SEED = 20261130
M_BAR, CV, N_MIN, N_MAX = 22.5, 0.3, 8, 45
CHUNK = 125
TAU = 0.5
TEAM_M = 3
ALLOCS = {'3arm': ['A', 'B', 'C'], '2armAC': ['A', 'C']}
CONTRASTS = {'3arm': {'B-A': [-1, 1, 0], 'C-A': [-1, 0, 1], 'C-B': [0, -1, 1]},
             '2armAC': {'C-A': [-1, 1]}}
SCEN_ID = {'USE': 0, 'WEU': 1}
ALLOC_ID = {'3arm': 0, '2armAC': 1}
FAM = {0: 'MAIN', 1: 'FALLBACK', 2: 'AWARE', 3: 'ATTEN', 4: 'TUTOR', 5: 'TEAM', 6: 'WEAK', 7: 'WEU', 8: 'EXTEND'}
SEC_OUTS = ['logG', 'logC', 'comply', 'cleaner', 'Ypn']


def load_cal():
    return json.load(open(os.path.join(HERE, '..', 'results', 'calibration.json')))


def cfg_for(cal, fam, var):
    c = dict(cal['cfg'])
    if fam == 2:
        c['LAMBDA_A'] = var
    if fam == 3:
        c['C_ATTEN'] = var
    if fam == 6:
        c.update(cal['H_weak'])
    return c


def tasks(cal, reps_null=2000, reps_alt=1000):
    th = [0.0] + cal['thetas']
    I = cal['icc_targets']
    cells = []   # (fam, var, scen, alloc, icc, ti, J)
    for ii in range(3):
        for ti in range(4):
            for J in [30, 45, 60, 90, 120]:
                cells.append((0, 0.0, 'USE', '3arm', ii, ti, J))
            for J in [20, 30, 45, 60, 90, 120]:
                cells.append((1, 0.0, 'USE', '2armAC', ii, ti, J))
    for lam in [0.15, 0.30]:
        for ti in [1, 2, 3]:
            for J in [45, 60, 90, 120]:
                cells.append((2, lam, 'USE', '3arm', 1, ti, J))
    for ca in [0.6, 1.0]:
        for ti in [1, 2, 3]:
            for J in [45, 60, 90, 120]:
                cells.append((3, ca, 'USE', '3arm', 1, ti, J))
    for ti in [0, 2, 3]:
        for J in [60, 90, 120]:            # J = lab sections; units = J / 2
            cells.append((4, TAU, 'USE', '3arm', 1, ti, J))
        for share in [0.5, 1.0]:
            for J in [60, 90, 120]:
                cells.append((5, share, 'USE', '3arm', 1, ti, J))
        for J in [60, 90, 120]:
            cells.append((6, 0.0, 'USE', '3arm', 1, ti, J))
    for ti in [0, 1, 2, 3]:
        for J in [60, 90, 120]:
            cells.append((7, 0.0, 'WEU', '3arm', 1, ti, J))
    for ii in [0, 1]:
        for ti in [2, 3]:
            for J in [180, 240, 360]:
                cells.append((8, 0.0, 'USE', '3arm', ii, ti, J))
    cells.append((8, 0.0, 'USE', '3arm', 1, 0, 360))
    out = []
    for (fam, var, scen, alloc, ii, ti, J) in cells:
        R = reps_null if ti == 0 else reps_alt
        for r0 in range(0, R, CHUNK):
            out.append(dict(fam=fam, var=var, scen=scen, alloc=alloc, ii=ii, icc=I[ii], ti=ti,
                            theta=th[ti], J=J, rep0=r0, rep1=min(R, r0 + CHUNK)))
    return out


def table_key(t):
    fam, var = t['fam'], t['var']
    ck = (fam, var) if fam in (2, 3, 6) else (-1, 0.0)    # -1 = base configuration
    return (t['scen'], ck, t['theta'])


def task_cost(t):
    n_arms = len(ALLOCS[t['alloc']])
    return (t['rep1'] - t['rep0']) * (t['J'] * 22.5 * 4e-6 + 0.004 * n_arms)


def plan(cal, K, quick=False, only=None):
    T = tasks(cal, 250, 125) if quick else tasks(cal)
    if only is not None:
        T = [t for t in T if t['fam'] in only]
    T.sort(key=lambda t: (table_key(t), t['J'], t['rep0']))
    tot = sum(task_cost(t) for t in T); per = tot / K
    shards = [[] for _ in range(K)]; k = 0; acc = 0.0
    for t in T:
        if acc >= per * (k + 1) and k < K - 1:
            k += 1
        shards[k].append(t); acc += task_cost(t)
    return shards


def cluster_sizes(rng, J):
    k = 1 / CV ** 2
    return np.clip(np.rint(rng.gamma(k, M_BAR / k, J)), N_MIN, N_MAX).astype(int)


def one_rep(sp, tabs, cfg, t, sd_u, sd_r, rng):
    arms = ALLOCS[t['alloc']]; p = len(arms); th = t['theta']; R = len(sp['regions'])
    fam = t['fam']
    if fam == 4:                                       # tutor-merged sections
        S = t['J']; J = S // 2
        sec_unit = np.repeat(np.arange(J), 2)
        n = cluster_sizes(rng, S)
        arm_j = rng.permutation(np.arange(J) % p)
        zt, zs_ = rng.standard_normal(J), rng.standard_normal(S)
        u_sec = sd_u * (np.sqrt(TAU) * zt[sec_unit] + np.sqrt(1 - TAU) * zs_)
        xt, xs = rng.standard_normal((J, R)), rng.standard_normal((S, R))
        eta_sec = model.eta_base(sp, cfg)[None, :] + sd_r * (np.sqrt(TAU) * xt[sec_unit] + np.sqrt(1 - TAU) * xs)
        sec = np.repeat(np.arange(S), n)
        cl = sec_unit[sec]
        u_obs, eta_obs = u_sec[sec], eta_sec[sec]
        team = np.ones(len(sec))
    else:
        J = t['J']
        n = cluster_sizes(rng, J)
        arm_j = rng.permutation(np.arange(J) % p)
        u = sd_u * rng.standard_normal(J)
        eta = model.eta_base(sp, cfg)[None, :] + sd_r * rng.standard_normal((J, R))
        if fam == 5:                                   # team submissions at some units
            is_team = np.zeros(J, bool)
            is_team[rng.permutation(J)[:int(round(t['var'] * J))]] = True
            n = np.where(is_team, np.maximum(2, np.rint(n / TEAM_M)).astype(int), n)
            msize = np.where(is_team, TEAM_M, 1)
        else:
            msize = np.ones(J, int)
        cl = np.repeat(np.arange(J), n)
        u_obs, eta_obs = u[cl], eta[cl]
        team = msize[cl]
    a_i = arm_j[cl]
    sdv = np.array([model.sd_v(a, th, cfg) for a in arms])[a_i] / np.sqrt(team)
    kappa = cfg['MU'] + u_obs + sdv * rng.standard_normal(len(cl))
    w = np.clip(kappa, 0, cfg['W_MAX'])
    des = np.empty(len(cl), dtype=np.int64)
    for k, a in enumerate(arms):
        m = a_i == k
        key = 'A' if (a == 'A' or th == 0) else a
        des[m] = model.sample(sp, tabs[key], w[m], eta_obs[m], rng, cfg)
    return J, arm_j, cl, des, float((kappa > cfg['W_MAX']).mean())


class TableCache:
    def __init__(self, cap=7):
        self.cap = cap; self.d = OrderedDict()

    def get(self, key, builder):
        if key in self.d:
            self.d.move_to_end(key); return self.d[key]
        v = builder()
        self.d[key] = v
        while len(self.d) > self.cap:
            self.d.popitem(last=False)
        return v


def main():
    unthrottle()
    k, K = int(sys.argv[1]), int(sys.argv[2])
    quick = '--quick' in sys.argv
    only = [int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')] if '--only' in sys.argv else None
    res_dir = os.path.join(HERE, '..', 'results')
    cal = load_cal()
    my = plan(cal, K, quick, only)[k]
    cache = TableCache()
    rows = []; t0 = time.time()
    for t in my:
        cfg = cfg_for(cal, t['fam'], t['var'])
        sp = model.load_space(t['scen'], cfg=cfg)
        tk = table_key(t)
        tabs = {'A': cache.get((tk[0], tk[1], 'A'), lambda: model.tables(sp, model.signal(sp, 'A', 0, cfg), cfg))}
        if t['theta'] > 0:
            for a in ALLOCS[t['alloc']][1:]:
                tabs[a] = cache.get((tk[0], tk[1], a, t['theta']),
                                    lambda a=a: model.tables(sp, model.signal(sp, a, t['theta'], cfg), cfg))
        sd_r = cal['sd_r'][str(t['icc'])]; sd_u = cal['ratio_u'] * sd_r
        names = list(CONTRASTS[t['alloc']]); C = [CONTRASTS[t['alloc']][c] for c in names]
        p = len(ALLOCS[t['alloc']])
        for rep in range(t['rep0'], t['rep1']):
            rng = np.random.default_rng(np.random.SeedSequence(
                [BASE_SEED, t['fam'], SCEN_ID[t['scen']], ALLOC_ID[t['alloc']], t['ii'], t['ti'], t['J'],
                 int(round(t['var'] * 100)), rep]))
            J, arm_j, cl, des, clipfrac = one_rep(sp, tabs, cfg, t, sd_u, sd_r, rng)
            for oc in ['Y'] + SEC_OUTS:
                y = sp[oc][des]
                nj, yb, Wt = est.summaries(y, cl, J)
                out, aux = est.contrast_all(nj, yb, Wt, arm_j, p, C)
                icc_hat = est.anova_icc(nj, yb, Wt, arm_j, p) if oc == 'Y' else np.nan
                meths = est.METHODS if oc == 'Y' else ['lmm']
                for m in meths:
                    for cn, (e, s, df) in zip(names, out[m]):
                        rows.append((t['fam'], t['var'], t['scen'], t['alloc'], t['icc'], t['theta'], t['J'], J,
                                     rep, cn, oc, m, e, s, df, icc_hat, int(nj.sum()), clipfrac))
    cols = ['fam', 'var', 'scenario', 'alloc', 'icc_target', 'theta', 'J', 'J_units', 'rep', 'contrast',
            'outcome', 'method', 'est', 'se', 'df', 'icc_hat', 'N', 'clipfrac']
    sub = 'shards_quick' if quick else 'shards'
    os.makedirs(os.path.join(res_dir, sub), exist_ok=True)
    tag = '' if only is None else 'f' + '-'.join(map(str, only)) + '_'
    pd.DataFrame(rows, columns=cols).to_parquet(os.path.join(res_dir, sub, f'shard_{tag}{k:02d}.parquet'), index=False)
    print(f'shard {k} done {len(my)} tasks {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
