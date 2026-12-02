"""Numbers quoted in the codebook anchor examples (US-East users, 150 ms brief, Multi-AZ
required), read from the design space so that constructed anchors are consistent with the model.
Y = service-matched regret (worst-score rule for breaches).  Output: results/anchor_numbers.csv
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import endpoint, model

REF = dict(region='us-east-1', web='m6i.large', policy='static', purchase='od', db='db.m6i.xlarge',
           az='Multi-AZ', s3='std', cdn=0)
CHANGES = [{}, {'region': 'ca-central-1'}, {'region': 'eu-north-1'}, {'region': 'eu-west-3'},
           {'region': 'sa-east-1'}, {'az': 'Single-AZ'}, {'web': 'm6g.large'}, {'policy': 'tt60'},
           {'purchase': 'commit1y'}, {'purchase': 'spot'}, {'cdn': 1}, {'s3': 'ia_lifecycle'},
           {'policy': 'tt60', 'purchase': 'commit1y'},
           {'region': 'ca-central-1', 'policy': 'tt60', 'purchase': 'commit1y'}]


def main():
    os.makedirs(os.path.join(HERE, '..', 'results'), exist_ok=True)
    ds = pd.read_parquet(model.DS)
    d = ds[ds.scenario == 'USE'].reset_index(drop=True)
    ep = endpoint.endpoint_arrays(d)
    rows = []
    for ch in CHANGES:
        q = dict(REF); q.update(ch); m = np.ones(len(d), bool)
        for k, v in q.items():
            m &= (d[k] == v).to_numpy()
        i = int(np.where(m)[0][0])
        rows.append(dict(change=';'.join(f'{k}={v}' for k, v in ch.items()) or 'reference',
                         cost_usd=d.cost_total[i], co2_LB_CCF_kg=d.co2_LB_CCF[i], co2_MB_AMZ_kg=d.co2_MB_AMZ[i],
                         embodied_CCF_kg=d.emb_CCF[i], rtt_ms=d.rtt_ms[i], compliant=bool(ep['comp'][i]),
                         Y=ep['Y'][i], raw_regret=ep['raw'][i]))
    pd.DataFrame(rows).round(3).to_csv(os.path.join(HERE, '..', 'results', 'anchor_numbers.csv'),
                                       index=False, lineterminator='\n')


if __name__ == '__main__':
    main()
