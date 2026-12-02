"""Fill the document templates (code/templates/*.md.tmpl) from results/numbers_trial.json,
results/transfer_numbers.json and results/anchor_numbers.csv. Placeholders: @@key@@ or
@@key|fmt@@ (Python format spec; 'pct1' = value x 100 with 1 decimal; 'abs1' = absolute value,
1 decimal). The run fails if any placeholder is left unfilled.
Outputs: docs/protocol.md, docs/codebook.md, docs/transfer_task.md
"""
import json, os, re, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, '..', 'results')
DOCS = os.path.join(HERE, '..', 'docs')


def anchors():
    a = pd.read_csv(os.path.join(RES, 'anchor_numbers.csv')).set_index('change')
    ref = a.loc['reference']
    def pc(ch, col):
        return 100 * (a.loc[ch, col] / ref[col] - 1)
    d = dict(ref_cost=f'{ref.cost_usd:,.0f}', ref_lb=f'{ref.co2_LB_CCF_kg:.0f}', ref_mb=f'{ref.co2_MB_AMZ_kg:.0f}',
             rtt_eun=f'{a.loc["region=eu-north-1", "rtt_ms"]:.0f}', rtt_sae=f'{a.loc["region=sa-east-1", "rtt_ms"]:.0f}')
    for tag, ch in [('cac', 'region=ca-central-1'), ('eun', 'region=eu-north-1'), ('tt60', 'policy=tt60'),
                    ('saz', 'az=Single-AZ'), ('m6g', 'web=m6g.large'), ('c1y', 'purchase=commit1y'), ('cdn', 'cdn=1')]:
        d[f'{tag}_cost_pct'] = f'{pc(ch, "cost_usd"):.1f}'
        d[f'{tag}_lb_pct'] = f'{pc(ch, "co2_LB_CCF_kg"):.1f}'
        d[f'{tag}_cost_abs'] = f'{abs(pc(ch, "cost_usd")):.0f}'
    return d


def lookup(key, N, T, A):
    if key.startswith('tt.'):
        k = key[3:]
        if k == 'sydney_cost_fmt':
            return f'{T["sydney_cost"]:,}'
        if k == 'singapore_cost_fmt':
            return f'{T["singapore_cost"]:,}'
        if k == 'naive_pct':
            return f'{100 * (T["grid_singapore"] / T["grid_sydney"] - 1):.0f}'
        return T[k]
    if key.startswith('an.'):
        return A[key[3:]]
    return N[key]


def fill(text, N, T, A):
    def rep(m):
        key, _, fmt = m.group(1).partition('|')
        v = lookup(key.strip(), N, T, A)
        if v is None:
            return 'n/a'
        if fmt == 'pct1':
            return f'{100 * v:.1f}'
        if fmt == 'pct0':
            return f'{100 * v:.0f}'
        if fmt == 'abs1':
            return f'{abs(v):.1f}'
        if fmt == 'abs2':
            return f'{abs(v):.2f}'
        if fmt == 'abs3':
            return f'{abs(v):.3f}'
        return format(v, fmt) if fmt else str(v)
    out = re.sub(r'@@([^@]+)@@', rep, text)
    assert '@@' not in out, 'unfilled placeholder'
    return out


# ---------------------------------------------------------------- tables generated from result files
def _csv(name):
    d = pd.read_csv(os.path.join(RES, name))
    if 'theta' in d:
        d['theta'] = d.theta.round(4)
    return d


def _f(x, k=2):
    return 'n/a' if x is None or (isinstance(x, float) and np.isnan(x)) else f'{x:.{k}f}'


def _thetas():
    return json.load(open(os.path.join(RES, 'calibration.json')))['thetas']


def t_holm(theta_idx):
    th = _thetas()[theta_idx]
    h = _csv('holm.csv'); h = h[h.fam.isin([0, 8]) & np.isclose(h.theta, th)]
    iccs = [0.05, 0.10, 0.20]
    rows = ['| J (units) | ' + ' | '.join(f'ICC {i:.2f}: H1 / H2 / both' for i in iccs) + ' |',
            '|---|' + '---|' * len(iccs)]
    for J in sorted(h.J.unique()):
        cells = []
        for i in iccs:
            q = h[(h.J == J) & np.isclose(h.icc_target, i)]
            cells.append('—' if q.empty else f'{q.H1.iloc[0]:.2f} / {q.H2.iloc[0]:.2f} / {q.both.iloc[0]:.2f}')
        rows.append(f'| {J} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(rows)


def t_effects(N):
    th = _thetas()
    rows = ['| ICC | θ | B − A: ΔY (log) | B − A: ΔY (%) | B − A: SD units | C − A: ΔY (log) | C − A: ΔY (%) | C − A: SD units | B − A: Δlog G (%) | B − A: Δlog C (%) | B − A: compliance (pp) |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    for i in [0.05, 0.10, 0.20]:
        for t in th:
            p = f'truth.USE.icc{i:.2f}.th{t}'
            rows.append(f'| {i:.2f} | {t} | {N[p + ".B.diff_Y"]:.3f} | {N[p + ".B.diff_Y_pct"]:.1f} | {N[p + ".B.diff_Y_sd"]:.3f} | '
                        f'{N[p + ".C.diff_Y"]:.3f} | {N[p + ".C.diff_Y_pct"]:.1f} | {N[p + ".C.diff_Y_sd"]:.3f} | '
                        f'{N[p + ".B.diff_logG_pct"]:.1f} | {N[p + ".B.diff_logC_pct"]:.2f} | {N[p + ".B.diff_comply_pp"]:.2f} |')
    return '\n'.join(rows)


def t_theta80():
    t = pd.read_csv(os.path.join(RES, 'theta80.csv'))
    rows = ['| J | ' + ' | '.join(f'ICC {i:.2f}: H1 / H2' for i in [0.05, 0.10, 0.20]) + ' | ICC 0.10: fallback C − A |',
            '|---|---|---|---|---|']
    for J in sorted(t.J.unique()):
        c = []
        for i in [0.05, 0.10, 0.20]:
            q = t[(t.J == J) & np.isclose(t.icc_target, i)].set_index('hypothesis').theta80
            g8 = lambda v: '> ' + str(_thetas()[2]) if v is None or (isinstance(v, float) and np.isnan(v)) else f'{v:.2f}'
            c.append(f'{g8(q.get("H1"))} / {g8(q.get("H2"))}' if 'H1' in q else '—')
        q = t[(t.J == J) & np.isclose(t.icc_target, 0.1) & (t.hypothesis == 'fallback_C-A')].theta80
        c.append(('> ' + str(_thetas()[2]) if np.isnan(q.iloc[0]) else f'{q.iloc[0]:.2f}') if len(q) else '—')
        rows.append(f'| {J} | ' + ' | '.join(c) + ' |')
    return '\n'.join(rows)


def t_fallback():
    s = _csv('trial_results.csv')
    s = s[(s.fam == 1) & (s.outcome == 'Y') & (s.method == 'lmm')]
    th = _thetas()
    rows = ['| J (units) | ' + ' | '.join(f'ICC {i:.2f}: θ low / mid / high' for i in [0.05, 0.10, 0.20]) + ' | Type I (ICC 0.05–0.20) |',
            '|---|---|---|---|---|']
    for J in sorted(s.J.unique()):
        c = []
        for i in [0.05, 0.10, 0.20]:
            q = s[(s.J == J) & np.isclose(s.icc_target, i)].set_index('theta').rej_dir
            c.append(' / '.join(f'{q[t]:.2f}' for t in th))
        n = s[(s.J == J) & (s.theta == 0)].rej
        c.append(f'{n.min():.3f}–{n.max():.3f}')
        rows.append(f'| {J} | ' + ' | '.join(c) + ' |')
    return '\n'.join(rows)


def t_sens():
    h = _csv('holm.csv'); th = _thetas()
    lab = {(0, 0.0): 'Base (MAIN)', (2, 0.15): 'Region awareness λ_A = 0.15 (all arms)', (2, 0.3): 'Region awareness λ_A = 0.30 (all arms)',
           (3, 0.6): 'Arm-C attenuation 0.6', (3, 1.0): 'Arm-C attenuation 1.0', (4, 0.5): 'Tutor-merged (column J = sections; units = J/2)',
           (5, 0.5): 'Team submissions at 50% of units', (5, 1.0): 'Team submissions at all units',
           (6, 0.0): 'Weak brief compliance (10% / 10%)', (7, 0.0): 'Western-Europe users'}
    rows = ['| Scenario (ICC 0.10, θ mid) | J = 60: H1 / H2 / both | J = 90 | J = 120 | null FWER (J = 60–120) |', '|---|---|---|---|---|']
    for (fam, var), name in lab.items():
        q = h[(h.fam == fam) & np.isclose(h['var'], var) & np.isclose(h.icc_target, 0.1)]
        c = []
        for J in [60, 90, 120]:
            x = q[(q.J == J) & np.isclose(q.theta, th[1])]
            c.append('—' if x.empty else f'{x.H1.iloc[0]:.2f} / {x.H2.iloc[0]:.2f} / {x.both.iloc[0]:.2f}')
        n = q[(q.theta == 0) & q.J.isin([60, 90, 120])].fwer_any_rej
        c.append('—' if n.empty else f'{n.min():.3f}–{n.max():.3f}')
        rows.append(f'| {name} | ' + ' | '.join(c) + ' |')
    return '\n'.join(rows)


def t_coout():
    s = _csv('trial_results.csv'); th = _thetas()[1]
    s = s[(s.fam == 0) & (s.method == 'lmm') & np.isclose(s.icc_target, 0.1) & np.isclose(s.theta, th)]
    names = {'Y': 'Service-matched regret Y', 'logG': 'Log carbon', 'logC': 'Log cost', 'comply': 'Brief compliance',
             'Ypn': 'Purchase-normalised regret', 'cleaner': 'Cleaner region'}
    rows = ['| Outcome | Contrast | True difference | Power J = 60 | J = 90 | J = 120 |', '|---|---|---|---|---|---|']  # C-B and binary outcomes: two-sided rejection rate
    for oc, nm in names.items():
        for c in ['B-A', 'C-A', 'C-B']:
            q = s[(s.outcome == oc) & (s.contrast == c)].set_index('J')
            col = 'rej_dir' if (oc in ('Y', 'Ypn', 'logG') and c != 'C-B') else 'rej'
            tv = q.true.iloc[0]
            tvs = f'{tv:.4f} ({100 * (np.exp(tv) - 1):.1f}%)' if oc in ('Y', 'Ypn', 'logG', 'logC') else f'{100 * tv:.2f} pp'
            rows.append(f'| {nm} | {c} | {tvs} | ' + ' | '.join(f'{q[col].get(J, np.nan):.2f}' for J in [60, 90, 120]) + ' |')
    return '\n'.join(rows)


def t_type1(N):
    s = _csv('trial_results.csv')
    y = s[(s.outcome == 'Y') & (s.theta == 0)]
    rows = ['| Method | MAIN three-arm (B−A, C−A, C−B) | FALLBACK A:C | All families | Coverage, non-null MAIN and FALLBACK (B−A, C−A) |',
            '|---|---|---|---|---|']
    nm = {'lmm': 'LMM (REML, t on J − p df)', 'cr2': 'OLS + CR2, Bell–McCaffrey df', 'cmt': 'Cluster-means t', 'ols': 'Naive OLS'}
    for m, lab in nm.items():
        a = y[(y.fam == 0) & (y.method == m)].rej; b = y[(y.fam == 1) & (y.method == m)].rej; c = y[y.method == m].rej
        rows.append(f'| {lab} | {a.min():.3f}–{a.max():.3f} | {b.min():.3f}–{b.max():.3f} | {c.min():.3f}–{c.max():.3f} | '
                    f'{N["coverage.main." + m + ".min"]:.3f}–{N["coverage.main." + m + ".max"]:.3f} |')
    return '\n'.join(rows)


def t_h3plan(contrast='C-A', alloc='3arm'):
    N = json.load(open(os.path.join(RES, 'numbers_trial.json')))
    P = {k.split('.')[-1]: v for k, v in N.items() if k.startswith('h3.plan_param.')}
    h = pd.read_csv(os.path.join(RES, 'h3_power.csv'))
    q = h[(h.alloc == alloc) & (h.contrast == contrast) & np.isclose(h.p0, P['p0']) & np.isclose(h.icc, P['icc']) &
          np.isclose(h.sens, P['sens']) & np.isclose(h.spec, P['spec'])]
    if alloc == '3arm':
        q = q[np.isclose(q.miss, P['miss'])]
    Js = sorted(q.J.unique())
    rows = ['| True difference (latent) | ' + ' | '.join(f'J = {J}' for J in Js) + ' |', '|---|' + '---|' * len(Js)]
    for dl in sorted(q.delta.unique()):
        x = q[np.isclose(q.delta, dl)].set_index('J')
        col = 'rej05_any' if dl == 0 else 'rej05'
        rows.append(f'| {"null (Type I, two-sided)" if dl == 0 else f"+{100 * dl:.0f} pp"} | ' + ' | '.join(f'{x[col][J]:.3f}' for J in Js) + ' |')
    return '\n'.join(rows)


def t_h3grid():
    h = pd.read_csv(os.path.join(RES, 'h3_power.csv'))
    g = h[(h.alloc == '3arm') & (h.contrast == 'C-A') & (h.delta > 0)]
    rows = ['| J | Difference | Power: min | median | max | Share of the 160 grid cells with power ≥ 0.80 |', '|---|---|---|---|---|---|']
    for (J, dl), q in g.groupby(['J', 'delta']):
        rows.append(f'| {J} | +{100 * dl:.0f} pp | {q.rej05.min():.2f} | {q.rej05.median():.2f} | {q.rej05.max():.2f} | {(q.rej05 >= 0.8).mean():.2f} |')
    return '\n'.join(rows)


def t_misdirection(N):
    rows = []
    for scen, iccs in [('USE', [0.05, 0.10, 0.20]), ('WEU', [0.10])]:
        for i in iccs:
            for t in _thetas():
                p = f'truth.{scen}.icc{i:.2f}.th{t}'
                rows.append(f'| {t}{" (WEU)" if scen == "WEU" else ""} | {i:.2f} | {N[p + ".B.diff_logG"]:.4f} ({N[p + ".B.diff_logG_pct"]:.1f}%) | '
                            f'{N[p + ".M.diff_logG"]:.4f} ({N[p + ".M.diff_logG_pct"]:.1f}%) | {N[p + ".M.retained_log_ratio"]:.3f} | '
                            f'{N[p + ".M.retained_pct_ratio"]:.3f} | {N[p + ".M.diff_comply_pp"]:.2f} | {N[p + ".M.diff_Y"]:+.4f} |')
    return '\n'.join(rows)


def tables(N):
    return {'holm_mid': t_holm(1), 'holm_high': t_holm(2), 'holm_low': t_holm(0), 'effects': t_effects(N),
            'theta80': t_theta80(), 'fallback': t_fallback(), 'sens': t_sens(), 'coout': t_coout(),
            'type1': t_type1(N), 'h3plan': t_h3plan(), 'h3plan_CB': t_h3plan('C-B'), 'h3grid': t_h3grid(),
            'h3fallback': t_h3plan('C-A', '2armAC'), 'misdirection': t_misdirection(N)}


def main():
    N = json.load(open(os.path.join(RES, 'numbers_trial.json')))
    T = json.load(open(os.path.join(RES, 'transfer_numbers.json')))
    A = anchors()
    os.makedirs(DOCS, exist_ok=True)
    TB = tables(N)
    for name in ['protocol.md', 'codebook.md', 'transfer_task.md']:
        src = open(os.path.join(HERE, 'templates', name + '.tmpl'), encoding='utf-8').read()
        src = re.sub(r'@@TABLE:([a-zA-Z0-9_]+)@@', lambda m: TB[m.group(1)], src)
        with open(os.path.join(DOCS, name), 'w', newline='\n', encoding='utf-8') as f:
            f.write(fill(src, N, T, A))
    print('docs written')


if __name__ == '__main__':
    main()
