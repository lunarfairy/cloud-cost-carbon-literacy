"""Primary endpoint of the revised protocol: SERVICE-MATCHED carbon regret, with explicit
scoring rules for every kind of submission.

Brief (primary): users in one geography; round-trip time to the hosting region <= LAT_MS
(150 ms); the database MUST be Multi-AZ (availability class of the brief). A design is
BRIEF-COMPLIANT when it is available in its region, meets the capacity rule of the model,
meets the latency limit and uses a Multi-AZ database.

Service-matched regret of a compliant submission d (natural log units):

    R(d) = log G(d) - min{ log G(d') : d' compliant, C(d') <= C(d) }

G = annual location-based carbon (CCF coefficients incl. embodied), C = annual cost (USD).
Because d itself is in its comparator set, R(d) >= 0 and the comparator set is never empty
for a compliant submission.

Scoring rules (pre-specified; implemented in `score`):
  S1 compliant, mapped             -> Y = R(d)
  S2 brief breach (latency, Single-AZ, capacity, unavailable region; mapped or not)
                                   -> Y = R_MAX, the largest R over all compliant designs of the
                                      frozen grid for that scenario ("worst-score rule"). A breach
                                      can therefore never score better than ANY compliant design,
                                      and an empty comparator set (breach cheaper than every
                                      compliant design) needs no separate rule.
  S3 compliant but unmappable      -> Y missing (primary LMM assumes MAR given arm, stratum and
                                      cluster); sensitivity: Y = R_MAX and Y = arm-A median.
  S4 not submitted                 -> Y missing (treatment-policy is not defined without a
                                      design); sensitivity: Y = R_MAX (composite) and delta-
                                      adjusted tipping point.
Co-outcomes recorded for every mapped submission: log G (realised location-based carbon),
log C (cost) and brief compliance (0/1), plus the type of breach.

Purchase-normalised regret (secondary): the same definition with every design's cost replaced by
the cost of its on-demand version, so purchase option (which never changes modelled carbon)
cannot change the comparator set.
"""
import numpy as np
import pandas as pd

LAT_MS = 150
PHYS = ['region', 'web', 'policy', 'db', 'az', 's3', 'cdn']   # all decisions except purchase


def frontier_regret(logC, logG, comp):
    """log G(d) - min log G over compliant designs with cost <= C(d); NaN if that set is empty."""
    o = np.argsort(logC[comp], kind='stable')
    cs = logC[comp][o]
    cm = np.minimum.accumulate(logG[comp][o])
    idx = np.searchsorted(cs, logC, side='right') - 1
    R = np.full(len(logC), np.nan)
    ok = idx >= 0
    R[ok] = logG[ok] - cm[idx[ok]]
    return R


def flags(d, lat_ms=LAT_MS):
    """Compliance flags for rows of the design-space table."""
    avail = d.available.to_numpy() & d.cap_feasible.to_numpy()
    lat_ok = (d.rtt_ms.to_numpy() <= lat_ms)
    multi = (d.az == 'Multi-AZ').to_numpy()
    comp = avail & lat_ok & multi
    return dict(avail=avail, lat_ok=lat_ok, multi=multi, comp=comp)


def od_cost(d):
    """Cost of the on-demand version of each design's physical configuration."""
    od = d[d.purchase == 'od'].set_index(PHYS).cost_total
    return d.set_index(PHYS).index.map(od).to_numpy(dtype=float)


def endpoint_arrays(d, lat_ms=LAT_MS):
    """Per-design arrays for a scenario table d (any subset of the 129,600-design grid).
    Comparators are always taken from the compliant designs of d, so pass the full scenario
    table (all designs) when the frontier is computed."""
    f = flags(d, lat_ms)
    logC = np.log(d.cost_total.to_numpy()); logG = np.log(d.co2_LB_CCF.to_numpy())
    raw = frontier_regret(logC, logG, f['comp'])
    rmax = float(np.nanmax(raw[f['comp']]))
    Y = np.where(f['comp'], raw, rmax)
    logCod = np.log(od_cost(d))
    raw_pn = frontier_regret(logCod, logG, f['comp'])
    rmax_pn = float(np.nanmax(raw_pn[f['comp']]))
    Ypn = np.where(f['comp'], raw_pn, rmax_pn)
    return dict(Y=Y, raw=raw, rmax=rmax, Ypn=Ypn, raw_pn=raw_pn, rmax_pn=rmax_pn,
                logC=logC, logG=logG, **f)


def score(sub, grid, ep, lat_ms=LAT_MS):
    """Score student submissions.
    sub  : DataFrame with columns region, web, policy, purchase, db, az, s3, cdn (mapped levels;
           NaN in any column = unmappable) and 'submitted' (bool).
    grid : scenario design table (the frozen grid), ep = endpoint_arrays(grid).
    Returns DataFrame with rule (S1-S4), Y, logG, logC, comply, breach_type."""
    keys = PHYS[:3] + ['purchase'] + PHYS[3:]
    lut = pd.Series(np.arange(len(grid)), index=pd.MultiIndex.from_frame(grid[keys]))
    out = []
    for r in sub.itertuples(index=False):
        rec = dict(rule=None, Y=np.nan, logG=np.nan, logC=np.nan, comply=np.nan, breach_type='')
        if not getattr(r, 'submitted', True):
            rec['rule'] = 'S4_not_submitted'; out.append(rec); continue
        vals = tuple(getattr(r, k) for k in keys)
        i = None
        if not any(pd.isna(v) for v in vals):
            i = lut.get(vals)
        if i is None:
            # unmappable: compliance judged from the brief checklist fields the grader records
            br = bool(getattr(r, 'grader_breach', False))
            if br:
                rec.update(rule='S2_breach_unmapped', Y=ep['rmax'], comply=0.0, breach_type='grader')
            else:
                rec['rule'] = 'S3_unmappable_compliant'
            out.append(rec); continue
        i = int(i)
        rec.update(logG=ep['logG'][i], logC=ep['logC'][i])
        if ep['comp'][i]:
            rec.update(rule='S1_compliant', Y=ep['raw'][i], comply=1.0)
        else:
            bt = [n for n, ok in [('latency', ep['lat_ok'][i]), ('single_AZ', ep['multi'][i]),
                                  ('unavailable_or_capacity', ep['avail'][i])] if not ok]
            rec.update(rule='S2_breach', Y=ep['rmax'], comply=0.0, breach_type='+'.join(bt))
        out.append(rec)
    return pd.DataFrame(out)
