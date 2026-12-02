"""Numbers for the common unassisted transfer task (transfer_task.md), read from the frozen
design-space model so that every figure given to students, and every scoring key, is consistent
with the model. Context: a workload whose users are in Australia (the 'AU' scenario of the cost
and carbon model), which no arm sees during the assessed design task (US-East users).
Output: results/transfer_numbers.csv, results/transfer_numbers.json
"""
import json, os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import model

REF = dict(web='m6i.large', policy='tt60', purchase='od', db='db.m6i.large', az='Multi-AZ', s3='std', cdn=0)
REGIONS = ['ap-southeast-2', 'ap-southeast-1', 'ap-northeast-1']
VARIANTS = [('reference', {}), ('commit1y', {'purchase': 'commit1y'}), ('single_AZ', {'az': 'Single-AZ'}),
            ('static', {'policy': 'static'})]
COLS = ['rtt_ms', 'cost_total', 'co2_LB_CCF', 'co2_MB_AMZ', 'co2_MB_LIST', 'co2_LB_BZ', 'co2_LB_G25',
        'emb_CCF', 'op_LB_CCF', 'kwh_total']


def main():
    os.makedirs(os.path.join(HERE, '..', 'results'), exist_ok=True)
    ds = pd.read_parquet(model.DS)
    d = ds[ds.scenario == 'AU']
    rows = []
    for reg in REGIONS:
        for name, ch in VARIANTS:
            q = dict(REF, region=reg); q.update(ch)
            m = np.ones(len(d), bool)
            for k, v in q.items():
                m &= (d[k] == v).to_numpy()
            x = d[m].iloc[0]
            rows.append(dict(region=reg, variant=name, **{c: float(x[c]) for c in COLS},
                             grid_kg_per_kwh=float(x.op_LB_CCF / x.kwh_total)))
    t = pd.DataFrame(rows)
    t.round(4).to_csv(os.path.join(HERE, '..', 'results', 'transfer_numbers.csv'), index=False, lineterminator='\n')
    ref = t[t.variant == 'reference'].set_index('region')
    syd, sin, tyo = ref.loc['ap-southeast-2'], ref.loc['ap-southeast-1'], ref.loc['ap-northeast-1']
    key = dict(
        sydney_cost=round(syd.cost_total), singapore_cost=round(sin.cost_total),
        cost_change_pct_sin_vs_syd=round(100 * (sin.cost_total / syd.cost_total - 1), 1),
        sydney_LB=round(syd.co2_LB_CCF, 1), singapore_LB=round(sin.co2_LB_CCF, 1), tokyo_LB=round(tyo.co2_LB_CCF, 1),
        LB_change_pct_sin_vs_syd=round(100 * (sin.co2_LB_CCF / syd.co2_LB_CCF - 1), 1),
        LB_BZ_change_pct=round(100 * (sin.co2_LB_BZ / syd.co2_LB_BZ - 1), 1),
        LB_G25_change_pct=round(100 * (sin.co2_LB_G25 / syd.co2_LB_G25 - 1), 1),
        MB_both=round(syd.co2_MB_AMZ, 1), MB_equal=bool(abs(syd.co2_MB_AMZ - sin.co2_MB_AMZ) < 1e-9),
        energy_kwh=round(syd.kwh_total, 1), embodied_kg=round(syd.emb_CCF, 1),
        grid_sydney=round(syd.grid_kg_per_kwh, 3), grid_singapore=round(sin.grid_kg_per_kwh, 3),
        grid_tokyo=round(tyo.grid_kg_per_kwh, 3),
        rtt_sydney=round(syd.rtt_ms), rtt_singapore=round(sin.rtt_ms), rtt_tokyo=round(tyo.rtt_ms),
        tokyo_cost=round(tyo.cost_total))
    v = t[t.region == 'ap-southeast-2'].set_index('variant')
    for name in ['commit1y', 'single_AZ', 'static']:
        key[f'syd_{name}_cost_pct'] = round(100 * (v.loc[name].cost_total / v.loc['reference'].cost_total - 1), 1)
        key[f'syd_{name}_LB_pct'] = round(100 * (v.loc[name].co2_LB_CCF / v.loc['reference'].co2_LB_CCF - 1), 1)
    with open(os.path.join(HERE, '..', 'results', 'transfer_numbers.json'), 'w', newline='\n') as f:
        json.dump(key, f, indent=1)
    print(json.dumps(key))


if __name__ == '__main__':
    main()
