"""Audit of the primary-endpoint rules on the full design grid (US-East, Western-Europe,
and Australian users, 150 ms). Verifies R_MAX, brief-breach scoring rules S1-S4, non-empty
comparators, and purchase-option sensitivity.
Output: results/endpoint_audit.json, results/purchase_only.csv
"""
import json, os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import endpoint, model

RES = os.path.join(HERE, '..', 'results')


def r(x, k=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), k)


def main():
    os.makedirs(RES, exist_ok=True)
    ds = pd.read_parquet(model.DS)
    out = {}; prow = []
    for sc in ['USE', 'WEU', 'AU']:
        d = ds[ds.scenario == sc].reset_index(drop=True)
        ep = endpoint.endpoint_arrays(d)
        avail = ep['avail']; comp = ep['comp']
        logC, logG = ep['logC'], ep['logG']
        raw = ep['raw']; br = avail & ~comp
        Rc = raw[comp]
        gi = np.where(comp)[0][np.argmin(logG[comp])]
        gmin = logG[comp].min()
        tie = comp & (np.abs(logG - gmin) < 1e-12)
        flat_cost = float(d.cost_total[tie].min())
        o = dict(
            n_grid=int(len(d)), n_available=int(avail.sum()), n_compliant=int(comp.sum()),
            R_compliant=dict(min=r(Rc.min()), mean=r(Rc.mean()), sd=r(Rc.std()), max=r(Rc.max()),
                             share_zero=r((Rc < 1e-12).mean())),
            R_MAX=r(ep['rmax']), R_MAX_purchase_normalised=r(ep['rmax_pn']),
            breaches=dict(n=int(br.sum()), latency=int((avail & ~ep['lat_ok']).sum()),
                          single_AZ=int((avail & ~ep['multi']).sum()),
                          raw_regret_negative=int((br & (raw < -1e-12)).sum()),
                          raw_regret_min=r(np.nanmin(raw[br])),
                          empty_comparator=int((br & np.isnan(raw)).sum())),
            rule_check=dict(min_Y_breach=r(ep['Y'][br].min()), max_Y_compliant=r(ep['Y'][comp].max()),
                            breach_never_better_than_any_compliant=bool(ep['Y'][br].min() >= ep['Y'][comp].max() - 1e-12),
                            compliant_min_Y=r(ep['Y'][comp].min()),
                            compliant_never_negative=bool(ep['Y'][comp].min() >= -1e-12),
                            compliant_comparator_never_empty=bool(~np.isnan(raw[comp]).any())),
            flat_frontier=dict(global_min_carbon_kg=r(np.exp(gmin), 3),
                               min_carbon_design=str(d.region[gi]) + ' ' + str(d.web[gi]) + ' ' + str(d.policy[gi]) + ' ' + str(d.db[gi]),
                               cheapest_cost_at_min_carbon_usd=r(flat_cost, 2),
                               share_compliant_with_R_equal_logG_minus_logGmin=r((d.cost_total[comp] >= flat_cost).mean())),
        )
        dd = d[comp].copy(); dd['R'] = raw[comp]; dd['Rpn'] = ep['raw_pn'][comp]
        pv = dd.pivot_table(index=endpoint.PHYS, columns='purchase', values='R').dropna()
        po = {}
        for a, b in [('od', 'commit1y'), ('od', 'spot'), ('commit1y', 'spot')]:
            df_ = pv[b] - pv[a]; ch = np.abs(df_) > 1e-9
            po[f'{a}_to_{b}'] = dict(n_families=int(len(df_)), n_changed=int(ch.sum()),
                                     n_lower=int((df_ < -1e-9).sum()), share_changed=r(ch.mean()),
                                     share_lower=r((df_ < -1e-9).mean()), share_higher=r((df_ > 1e-9).mean()),
                                     mean_change=r(df_.mean()), median_abs_change_if_changed=r(np.median(np.abs(df_[ch])) if ch.any() else 0.0),
                                     max_drop=r(df_.min()), pct_ratio_max_drop=r(100 * (np.exp(df_.min()) - 1), 1))
            prow.append(dict(scenario=sc, change=f'{a}->{b}', **po[f'{a}_to_{b}']))
        rng_ = pv.max(1) - pv.min(1)
        po['any_purchase_change'] = dict(share_families_where_purchase_changes_R=r((rng_ > 1e-9).mean()),
                                         mean_range=r(rng_.mean()), max_range=r(rng_.max()))
        pvn = dd.pivot_table(index=endpoint.PHYS, columns='purchase', values='Rpn').dropna()
        po['purchase_normalised_share_changed'] = r(((pvn.max(1) - pvn.min(1)) > 1e-9).mean())
        o['purchase_only'] = po
        o['Y_vs_Ypn'] = dict(share_equal=r((np.abs(ep['Y'][avail] - ep['Ypn'][avail]) < 1e-9).mean()),
                             mean_abs_diff=r(np.abs(ep['Y'][avail] - ep['Ypn'][avail]).mean()))
        i_breach = int(np.where(br)[0][0])
        sub = pd.DataFrame([
            dict(d.loc[int(np.where(comp)[0][0]), ['region', 'web', 'policy', 'purchase', 'db', 'az', 's3', 'cdn']].to_dict(), submitted=True),
            dict(d.loc[i_breach, ['region', 'web', 'policy', 'purchase', 'db', 'az', 's3', 'cdn']].to_dict(), submitted=True),
            dict(region='us-east-1', web='lambda', policy=np.nan, purchase='od', db='aurora-serverless', az='Multi-AZ',
                 s3='std', cdn=0, submitted=True, grader_breach=False),
            dict(region='us-east-1', web='lambda', policy=np.nan, purchase='od', db='aurora-serverless', az='Single-AZ',
                 s3='std', cdn=0, submitted=True, grader_breach=True),
            dict(region=np.nan, web=np.nan, policy=np.nan, purchase=np.nan, db=np.nan, az=np.nan, s3=np.nan, cdn=np.nan,
                 submitted=False)])
        sc_ = endpoint.score(sub, d, ep)
        o['scoring_examples'] = [dict(case=c, rule=rr, Y=r(y), comply=r(cm), breach_type=bt) for c, rr, y, cm, bt in zip(
            ['first compliant grid design', 'mapped brief-breaching design', 'unmappable, grader: compliant',
             'unmappable, grader: breach', 'not submitted'], sc_.rule, sc_.Y, sc_.comply, sc_.breach_type)]
        out[sc] = o
    with open(os.path.join(RES, 'endpoint_audit.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1)
    pd.DataFrame(prow).to_csv(os.path.join(RES, 'purchase_only.csv'), index=False, lineterminator='\n')
    print(json.dumps({k: v['rule_check'] for k, v in out.items()}))


if __name__ == '__main__':
    main()
