"""True (population) arm means, variances and ICCs of every outcome for every simulated
configuration, by quadrature over v (40 Gauss-Hermite nodes) and common-random-number Monte
Carlo over 40,000 clusters. Usage: python truth.py SHARD NSHARDS ; then python truth.py merge
Output: results/truth_shards/*.json -> results/truth.json
"""
import glob, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from unthrottle import unthrottle
import model, quad
from sim import cfg_for, load_cal

RES = os.path.join(HERE, '..', 'results')


def jobs(cal):
    th = cal['thetas']; J = []
    full = [('A', 0.0)] + [(a, t) for a in 'BCM' for t in th]
    for icc in cal['icc_targets']:
        J += [dict(scen='USE', fam=0, var=0.0, icc=icc, arm=a, theta=t, team=1) for a, t in full]
    J += [dict(scen='WEU', fam=7, var=0.0, icc=0.1, arm=a, theta=t, team=1) for a, t in full]
    for lam in [0.15, 0.30]:
        J += [dict(scen='USE', fam=2, var=lam, icc=0.1, arm=a, theta=t, team=1) for a, t in full]
    for ca in [0.6, 1.0]:
        J += [dict(scen='USE', fam=3, var=ca, icc=0.1, arm='C', theta=t, team=1) for t in th]
    J += [dict(scen='USE', fam=5, var=1.0, icc=0.1, arm=a, theta=t, team=3) for a, t in full if a != 'M']
    J += [dict(scen='USE', fam=6, var=0.0, icc=0.1, arm=a, theta=t, team=1) for a, t in full]
    return J


def main_shard(k, K):
    unthrottle()
    cal = load_cal(); out = []; tabs = {}; t0 = time.time()
    js = jobs(cal)
    js = sorted(js, key=lambda j: (j['scen'], j['fam'], j['var'], j['arm'], j['theta']))
    mine = js[k::K]
    for j in mine:
        cfg = cfg_for(cal, j['fam'], j['var'])
        sp = model.load_space(j['scen'], cfg=cfg)
        key = (j['scen'], j['fam'] if j['fam'] in (2, 3, 6) else 0, j['var'], j['arm'], j['theta'])
        if key not in tabs:
            tabs.clear()
            tabs[key] = model.tables(sp, model.signal(sp, j['arm'], j['theta'], cfg), cfg, want_cdf=False)
        sr = cal['sd_r'][str(j['icc'])]
        p = quad.pop(sp, tabs[key], cal['ratio_u'] * sr, sr, model.sd_v(j['arm'], j['theta'], cfg, j['team']), cfg)
        for oc, v in p.items():
            out.append(dict(j, outcome=oc, sd_r=sr, mean=v['mean'], var_total=v['var'],
                            between=v['between'], icc_outcome=v['icc']))
        print(k, j, round(time.time() - t0, 1), flush=True)
    os.makedirs(os.path.join(RES, 'truth_shards'), exist_ok=True)
    with open(os.path.join(RES, 'truth_shards', f'truth_{k:02d}.json'), 'w', newline='\n') as f:
        json.dump(out, f)


def merge():
    os.makedirs(RES, exist_ok=True)
    rows = []
    for f in sorted(glob.glob(os.path.join(RES, 'truth_shards', 'truth_*.json'))):
        rows += json.load(open(f))
    with open(os.path.join(RES, 'truth.json'), 'w', newline='\n') as f:
        json.dump(dict(n_clusters=quad.N_CLUSTERS, seed=quad.SEED, v_nodes=40, rows=rows), f, indent=0)
    print('truth rows', len(rows))


if __name__ == '__main__':
    if sys.argv[1] == 'merge':
        merge()
    else:
        main_shard(int(sys.argv[1]), int(sys.argv[2]))
