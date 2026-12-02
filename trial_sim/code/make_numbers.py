"""Collect every quotable number of the Study 3 trial-design track into results/numbers_trial.json
(flat keys) from results/trial_results.csv (already written by aggregate.py; this script adds
nothing to it). Planning decisions are applied here by DECLARED RULES (see PLAN below).
"""
import json, os, sys
import numpy as np, pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, '..', 'results')
sys.path.insert(0, HERE)
import sim

# Declared planning rules (fixed before the protocol text was written):
PLAN = dict(icc=0.10, theta_index=1,            # planning ICC and middle uptake level
            power=0.80,
            h3=dict(p0=0.25, delta=0.12, icc=0.05, sens=0.90, spec=0.90, miss=0.20))
OUT = {}


def put(k, v, nd=4):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        OUT[k] = None
    elif isinstance(v, (bool, np.bool_)):
        OUT[k] = bool(v)
    elif isinstance(v, (int, np.integer)):
        OUT[k] = int(v)
    elif isinstance(v, (float, np.floating)):
        OUT[k] = round(float(v), nd)
    else:
        OUT[k] = v


def flat(prefix, d):
    for k, v in d.items():
        if isinstance(v, dict):
            flat(f'{prefix}.{k}', v)
        elif isinstance(v, list):
            put(f'{prefix}.{k}', json.dumps(v))
        else:
            put(f'{prefix}.{k}', v)


def fi(x):
    return f'{x:.2f}'


def main():
    os.makedirs(RES, exist_ok=True)
    cal = json.load(open(os.path.join(RES, 'calibration.json')))
    th = cal['thetas']; thm = th[PLAN['theta_index']]
    put('meta.base_seed', sim.BASE_SEED); put('meta.h3_seed', 20261201); put('meta.quad_seed', 20261106)
    put('meta.thetas', json.dumps(th)); put('meta.theta_low', th[0]); put('meta.theta_mid', th[1]); put('meta.theta_high', th[2])
    for k, v in cal['sd_r'].items():
        put(f'meta.sd_r.icc{float(k):.2f}', v); put(f'meta.sd_u.icc{float(k):.2f}', cal['ratio_u'] * v)
    put('meta.H_SAZ', cal['cfg']['H_SAZ']); put('meta.H_LAT', cal['cfg']['H_LAT'])
    put('meta.H_SAZ_weak', cal['H_weak']['H_SAZ']); put('meta.H_LAT_weak', cal['H_weak']['H_LAT'])
    put('meta.breach_target_saz', cal['breach_targets']['saz']); put('meta.breach_target_lat', cal['breach_targets']['lat'])
    put('meta.n_choice_set', cal['n_choice_set']); put('meta.reps_null', 2000); put('meta.reps_alt', 1000)
    T = sim.tasks(cal); put('meta.n_replications_trial', sum(t['rep1'] - t['rep0'] for t in T))
    rng = np.random.default_rng(1)
    n = np.concatenate([sim.cluster_sizes(rng, 1000) for _ in range(200)])
    put('meta.cluster_size_mean', n.mean(), 2); put('meta.cluster_size_cv', n.std() / n.mean(), 3)
    for k, v in cal['cfg'].items():
        put(f'meta.cfg.{k}', v)
    # endpoint audit
    ea = json.load(open(os.path.join(RES, 'endpoint_audit.json')))
    for sc, o in ea.items():
        o = dict(o); o.pop('scoring_examples', None)
        flat(f'endpoint.{sc}', o)
    # truths
    tr = pd.DataFrame(json.load(open(os.path.join(RES, 'truth.json')))['rows'])
    tr['theta'] = tr.theta.round(4)

    def g(scen, fam, var, icc, arm, t, oc, what='mean'):
        what = {'var': 'var_total', 'icc': 'icc_outcome'}.get(what, what)
        q = tr[(tr.scen == scen) & (tr.fam == fam) & np.isclose(tr['var'], var) & np.isclose(tr.icc, icc) &
               (tr.arm == arm) & np.isclose(tr.theta, t) & (tr.outcome == oc)]
        return float(q[what].iloc[0])
    for scen, fam, iccs in [('USE', 0, cal['icc_targets']), ('WEU', 7, [0.1]), ('USE', 6, [0.1])]:
        tag = {0: scen, 7: 'WEU', 6: 'USE_weak'}[fam]
        for icc in iccs:
            pre = f'truth.{tag}.icc{icc:.2f}'
            for oc in ['Y', 'logG', 'logC', 'comply', 'saz', 'latb', 'cleaner', 'Ypn']:
                put(f'{pre}.A.mean_{oc}', g(scen, fam, 0.0, icc, 'A', 0.0, oc))
            put(f'{pre}.A.sd_Y', np.sqrt(g(scen, fam, 0.0, icc, 'A', 0.0, 'Y', 'var')))
            put(f'{pre}.A.icc_Y', g(scen, fam, 0.0, icc, 'A', 0.0, 'Y', 'icc'))
            put(f'{pre}.A.icc_logG', g(scen, fam, 0.0, icc, 'A', 0.0, 'logG', 'icc'))
            sdA = np.sqrt(g(scen, fam, 0.0, icc, 'A', 0.0, 'Y', 'var'))
            for t in th:
                for arm in ['B', 'C', 'M']:
                    p = f'{pre}.th{t}.{arm}'
                    for oc in ['Y', 'logG', 'logC', 'Ypn']:
                        dlt = g(scen, fam, 0.0, icc, arm, t, oc) - g(scen, fam, 0.0, icc, 'A', 0.0, oc)
                        put(f'{p}.diff_{oc}', dlt); put(f'{p}.diff_{oc}_pct', 100 * (np.exp(dlt) - 1), 2)
                    put(f'{p}.diff_Y_sd', (g(scen, fam, 0.0, icc, arm, t, 'Y') - g(scen, fam, 0.0, icc, 'A', 0.0, 'Y')) / sdA)
                    for oc in ['comply', 'saz', 'latb', 'cleaner']:
                        put(f'{p}.diff_{oc}_pp', 100 * (g(scen, fam, 0.0, icc, arm, t, oc) - g(scen, fam, 0.0, icc, 'A', 0.0, oc)), 2)
                        put(f'{p}.{oc}', g(scen, fam, 0.0, icc, arm, t, oc))
                    put(f'{p}.icc_Y', g(scen, fam, 0.0, icc, arm, t, 'Y', 'icc'))
                dB = OUT[f'{pre}.th{t}.B.diff_logG']; dM = OUT[f'{pre}.th{t}.M.diff_logG']
                put(f'{pre}.th{t}.M.retained_log_ratio', dM / dB, 3)
                put(f'{pre}.th{t}.M.retained_pct_ratio', (np.exp(dM) - 1) / (np.exp(dB) - 1), 3)
                dBy = OUT[f'{pre}.th{t}.B.diff_Y']; dMy = OUT[f'{pre}.th{t}.M.diff_Y']
                put(f'{pre}.th{t}.M.retained_Y_ratio', dMy / dBy, 3)
    # induced SD effects across ICCs
    for t in th:
        v = [OUT[f'truth.USE.icc{i:.2f}.th{t}.B.diff_Y_sd'] for i in cal['icc_targets']]
        put(f'truth.USE.th{t}.B.diff_Y_sd_min', min(v)); put(f'truth.USE.th{t}.B.diff_Y_sd_max', max(v))
    # sensitivity truths
    for lam in [0.15, 0.30]:
        for oc in ['comply', 'cleaner', 'Y', 'logG']:
            put(f'truth.aware{lam:.2f}.A.mean_{oc}', g('USE', 2, lam, 0.1, 'A', 0.0, oc))
        for t in th:
            for arm in 'BC':
                put(f'truth.aware{lam:.2f}.th{t}.{arm}.diff_Y', g('USE', 2, lam, 0.1, arm, t, 'Y') - g('USE', 2, lam, 0.1, 'A', 0.0, 'Y'))
                put(f'truth.aware{lam:.2f}.th{t}.{arm}.diff_logG', g('USE', 2, lam, 0.1, arm, t, 'logG') - g('USE', 2, lam, 0.1, 'A', 0.0, 'logG'))
    for ca in [0.6, 1.0]:
        for t in th:
            put(f'truth.atten{ca:.1f}.th{t}.C.diff_Y', g('USE', 3, ca, 0.1, 'C', t, 'Y') - g('USE', 0, 0.0, 0.1, 'A', 0.0, 'Y'))
    # simulation performance
    s = pd.read_csv(os.path.join(RES, 'trial_results.csv'))
    s['theta'] = s.theta.round(4)
    y = s[(s.outcome == 'Y')]
    nul = y[(y.theta == 0)]
    for (fam, alloc, meth), q in nul.groupby(['fam', 'alloc', 'method']):
        put(f'type1.fam{fam}.{alloc}.{meth}.min', q.rej.min()); put(f'type1.fam{fam}.{alloc}.{meth}.max', q.rej.max())
        put(f'type1.fam{fam}.{alloc}.{meth}.ncells', len(q))
    q = nul[(nul.fam == 0) & (nul.method == 'ols') & (nul.contrast == 'B-A')]
    for icc, qq in q.groupby('icc_target'):
        put(f'type1.main.ols.icc{icc:.2f}.min', qq.rej.min()); put(f'type1.main.ols.icc{icc:.2f}.max', qq.rej.max())
    put('type1.mcse_null_cell', np.sqrt(0.05 * 0.95 / 2000))
    alt = y[(y.theta > 0) & y.fam.isin([0, 1]) & y.contrast.isin(['B-A', 'C-A'])]
    for meth, q in alt.groupby('method'):
        put(f'coverage.main.{meth}.min', q['cov'].min()); put(f'coverage.main.{meth}.max', q['cov'].max())
        put(f'bias.main.{meth}.max_abs_over_mcse', (q.bias.abs() / q.bias_mcse).max(), 2)
        put(f'bias.main.{meth}.max_abs', q.bias.abs().max(), 5)
    cb = y[(y.theta > 0) & (y.fam == 0) & (y.contrast == 'C-B')]
    for meth, q in cb.groupby('method'):
        put(f'coverage.CB.{meth}.min', q['cov'].min()); put(f'coverage.CB.{meth}.max', q['cov'].max())
    put('max_clip_fraction_w', s.clipfrac.max(), 6)
    h = pd.read_csv(os.path.join(RES, 'holm.csv')); h['theta'] = h.theta.round(4)
    put('type1.holm_fwer_main.min', h[(h.fam == 0) & (h.theta == 0)].fwer_any_rej.min())
    put('type1.holm_fwer_main.max', h[(h.fam == 0) & (h.theta == 0)].fwer_any_rej.max())
    for r in h.itertuples():
        base = {0: 'holm.main', 2: f'holm.aware{r.var:.2f}', 3: f'holm.atten{r.var:.1f}', 4: 'holm.tutor',
                5: f'holm.team{r.var:.1f}', 6: 'holm.weak', 7: 'holm.WEU', 8: 'holm.extend'}[r.fam]
        for c in ['H1', 'H2', 'both', 'any']:
            put(f'{base}.icc{r.icc_target:.2f}.th{r.theta}.J{r.J}.{c}', getattr(r, c), 3)
    # J80 by rule (MAIN): smallest J in grid with power >= 0.80
    main = h[h.fam == 0]
    for (icc, t), q in main.groupby(['icc_target', 'theta']):
        for c in ['H1', 'H2', 'both']:
            ok = q[q[c] >= PLAN['power']].J
            put(f'J80.main.icc{icc:.2f}.th{t}.{c}', int(ok.min()) if len(ok) else None)
    t80 = pd.read_csv(os.path.join(RES, 'theta80.csv'))
    for r in t80.itertuples():
        put(f'theta80.{r.hypothesis}.icc{r.icc_target:.2f}.J{r.J}', r.theta80, 3)
    # fallback A:C
    fb = y[(y.fam == 1) & (y.method == 'lmm')]
    for r in fb.itertuples():
        put(f'fallback.icc{r.icc_target:.2f}.th{r.theta}.J{r.J}.power', r.rej_dir, 3)
    # unadjusted LMM power per contrast and co-outcomes in MAIN at planning ICC
    co = s[(s.fam == 0) & (s.method == 'lmm') & np.isclose(s.icc_target, PLAN['icc'])]
    for r in co.itertuples():
        put(f'power.main.icc0.10.{r.contrast}.{r.outcome}.th{r.theta}.J{r.J}', r.rej_dir if r.outcome in ('Y', 'Ypn', 'logG') else r.rej, 3)
        if r.theta > 0 and r.J == 90:
            put(f'trueeff.main.icc0.10.{r.contrast}.{r.outcome}.th{r.theta}', r.true)
    put('icchat.main.null.icc0.10', y[(y.fam == 0) & (y.theta == 0) & np.isclose(y.icc_target, 0.1) & (y.method == 'lmm')].icc_hat.mean())
    # team: observations per unit
    tm = s[(s.fam == 5) & (s.outcome == 'Y') & (s.method == 'lmm') & (s.contrast == 'B-A') & (s.theta == 0)]
    for r in tm.itertuples():
        put(f'team{r.var:.1f}.J{r.J}.mean_N', r.mean_N, 1)
    mn = s[(s.fam == 0) & (s.outcome == 'Y') & (s.method == 'lmm') & (s.contrast == 'B-A') & (s.theta == 0) & np.isclose(s.icc_target, 0.1)]
    for r in mn.itertuples():
        put(f'main.J{r.J}.mean_N', r.mean_N, 1)
    # H3
    h3 = pd.read_csv(os.path.join(RES, 'h3_power.csv'))
    P = PLAN['h3']
    for alloc in ['3arm', '2armAC']:
        q = h3[(h3.alloc == alloc) & (h3.contrast == 'C-A') & (h3.delta == 0)]
        put(f'h3.{alloc}.type1.min', q.rej05_any.min()); put(f'h3.{alloc}.type1.max', q.rej05_any.max())
    qa = h3[(h3.alloc == '3arm') & (h3.delta > 0)]
    put('h3.coverage.min', qa['cov'].min()); put('h3.coverage.max', qa['cov'].max())
    plan_q = h3[(h3.alloc == '3arm') & np.isclose(h3.p0, P['p0']) & np.isclose(h3.icc, P['icc']) &
                np.isclose(h3.sens, P['sens']) & np.isclose(h3.spec, P['spec']) & np.isclose(h3.miss, P['miss'])]
    for r in plan_q.itertuples():
        put(f'h3.plan.{r.contrast}.d{r.delta:.2f}.J{r.J}', r.rej05, 3)
        put(f'h3.plan.{r.contrast}.d{r.delta:.2f}.J{r.J}.a025', r.rej025, 3)
    for c in ['C-A', 'C-B']:
        q = plan_q[(plan_q.contrast == c) & np.isclose(plan_q.delta, P['delta'])]
        ok = q[q.rej05 >= PLAN['power']].J
        put(f'h3.J80.plan.{c}', int(ok.min()) if len(ok) else None)
    # full grid summary at each J: share of grid cells with power >= 0.8; min/max
    grid = h3[(h3.alloc == '3arm') & (h3.contrast == 'C-A') & (h3.delta > 0)]
    for J, q in grid.groupby('J'):
        put(f'h3.grid.J{J}.share_cells_power80', (q.rej05 >= 0.8).mean(), 3)
        put(f'h3.grid.J{J}.min_power', q.rej05.min(), 3); put(f'h3.grid.J{J}.max_power', q.rej05.max(), 3)
        for dl, qq in q.groupby('delta'):
            put(f'h3.grid.J{J}.d{dl:.2f}.share_cells_power80', (qq.rej05 >= 0.8).mean(), 3)
            put(f'h3.grid.J{J}.d{dl:.2f}.min_power', qq.rej05.min(), 3)
    fbh = h3[(h3.alloc == '2armAC') & (h3.contrast == 'C-A') & np.isclose(h3.p0, P['p0']) & np.isclose(h3.icc, P['icc'])]
    for r in fbh.itertuples():
        put(f'h3.fallback.d{r.delta:.2f}.J{r.J}', r.rej05, 3)
    # precision: expected 95% CI half-width (t x mean model SE) under the null, LMM, MAIN
    pr = y[(y.fam == 0) & (y.method == 'lmm') & (y.theta == 0)]
    for r in pr.itertuples():
        hw = stats.t.ppf(0.975, r.mean_df) * r.mean_se
        put(f'precision.main.icc{r.icc_target:.2f}.J{r.J}.{r.contrast}.halfwidth', hw)
        put(f'precision.main.icc{r.icc_target:.2f}.J{r.J}.{r.contrast}.halfwidth_pct', 100 * (np.exp(hw) - 1), 1)
    # H3 coverage cell
    put('h3.coverage.min_cell', json.dumps(h3.loc[h3['cov'].idxmin(), ['alloc', 'contrast', 'p0', 'delta', 'icc', 'sens', 'spec', 'miss', 'J']].astype(str).to_dict()))
    # figure configuration for panel c (planning scenario of H3)
    with open(os.path.join(RES, 'h3_figure_cfg.json'), 'w', newline='\n') as f:
        json.dump(PLAN['h3'], f)
    put('h3.attenuation_plan', P['sens'] + P['spec'] - 1)
    for k, v in PLAN['h3'].items():
        put(f'h3.plan_param.{k}', v)
    put('plan.icc', PLAN['icc']); put('plan.theta', thm)
    # validation
    vs = json.load(open(os.path.join(RES, 'validate_sampler.json'))); ve = json.load(open(os.path.join(RES, 'validate_est.json')))
    flat('validation.sampler', {k: v for k, v in vs.items() if k != 'rows'})
    flat('validation.est', {k: v for k, v in ve.items() if k not in ('rows', 'note_sm_se')})
    flat('transfer', json.load(open(os.path.join(RES, 'transfer_numbers.json'))))
    with open(os.path.join(RES, 'numbers_trial.json'), 'w', newline='\n') as f:
        json.dump(OUT, f, indent=0, sort_keys=True)
    print('numbers', len(OUT))


if __name__ == '__main__':
    main()
