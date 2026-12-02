"""Calibrate the generative choice model (rules declared before any trial replication was run).

  * Uptake levels theta: 0.2822 / 0.4662 / 0.6433 (low / mid /
    high uptake of the displayed carbon) are kept as the primary effect parameterisation, so
    effects are reported on the theta scale with the induced SD effect per ICC.
  * Brief-breach penalties: H_SAZ (Single-AZ database) and H_LAT (region beyond the 150 ms
    limit) are solved so that, in arm A at the planning ICC 0.10 (US-East users), 5% of
    submissions use a Single-AZ database and 3% breach the latency limit.
  * Cluster SD of region practice sd_r is solved so that the ICC of the primary outcome Y in arm A
    equals 0.05, 0.10 or 0.20 (sd_u = RATIO_U * sd_r). H and sd_r are solved jointly at
    ICC 0.10 by fixed-point iteration, then H is held fixed while sd_r is solved at 0.05 and 0.20.
  * Weak-compliance sensitivity: breach targets 10% Single-AZ and 10% latency at sd_r(0.10).
Solving uses 10,000 Monte Carlo clusters; reported truths (truth.py) use 40,000.
Output: results/calibration.json
"""
import json, os, sys, time
import numpy as np
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from unthrottle import unthrottle
unthrottle()
import model, quad

RATIO_U = 0.25
ICC_TARGETS = [0.05, 0.10, 0.20]
THETAS = [0.2822, 0.4662, 0.6433]
TARGET_SAZ, TARGET_LAT = 0.05, 0.03
WEAK_SAZ, WEAK_LAT = 0.10, 0.10
NC = 10000
OUT = os.path.join(HERE, '..', 'results', 'calibration.json')


def main():
    os.makedirs(os.path.join(HERE, '..', 'results'), exist_ok=True)
    t0 = time.time()
    cfg = dict(model.CFG)
    sp = model.load_space('USE', cfg=cfg)
    tabA = model.tables(sp, model.signal(sp, 'A', 0, cfg), cfg, want_cdf=False)

    def P(outs, sr, c):
        return quad.pop(sp, tabA, RATIO_U * sr, sr, c['SD_V'], c, n_clusters=NC, outs=outs)

    def solve_h(c, sr, t_saz, t_lat):
        for _ in range(3):
            c['H_SAZ'] = brentq(lambda h: P(['saz'], sr, dict(c, H_SAZ=h))['saz']['mean'] - t_saz,
                                -12, 2, xtol=1e-4)
            c['H_LAT'] = brentq(lambda h: P(['latb'], sr, dict(c, H_LAT=h))['latb']['mean'] - t_lat,
                                -12, 4, xtol=1e-4)
        return c

    def solve_sr(c, tgt):
        return brentq(lambda s: P(['Y'], s, c)['Y']['icc'] - tgt, 0.05, 6.0, xtol=1e-4)

    sr = 1.27
    log = []
    for it in range(4):
        cfg = solve_h(cfg, sr, TARGET_SAZ, TARGET_LAT)
        sr_new = solve_sr(cfg, 0.10)
        log.append(dict(it=it, H_SAZ=cfg['H_SAZ'], H_LAT=cfg['H_LAT'], sd_r=sr_new))
        print(log[-1], time.time() - t0, flush=True)
        if abs(sr_new - sr) < 2e-4:
            sr = sr_new; break
        sr = sr_new
    sd_r = {0.10: sr}
    for tgt in [0.05, 0.20]:
        sd_r[tgt] = solve_sr(cfg, tgt)
        print('sd_r', tgt, sd_r[tgt], flush=True)
    weak = solve_h(dict(cfg), sd_r[0.10], WEAK_SAZ, WEAK_LAT)
    print('weak', weak['H_SAZ'], weak['H_LAT'], flush=True)
    res = dict(cfg=cfg, ratio_u=RATIO_U, icc_targets=ICC_TARGETS, thetas=THETAS,
               breach_targets=dict(saz=TARGET_SAZ, lat=TARGET_LAT),
               weak_breach_targets=dict(saz=WEAK_SAZ, lat=WEAK_LAT),
               H_weak=dict(H_SAZ=weak['H_SAZ'], H_LAT=weak['H_LAT']),
               sd_r={str(k): v for k, v in sd_r.items()}, iterations=log,
               solve_clusters=NC, n_choice_set=int(len(sp['Y'])), rmax=sp['rmax'],
               runtime_s=time.time() - t0)
    with open(OUT, 'w', newline='\n') as f:
        json.dump(res, f, indent=1)


if __name__ == '__main__':
    main()
