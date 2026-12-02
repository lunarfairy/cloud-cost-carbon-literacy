"""Generative choice model of student submissions. Planning assumptions only;
not a claim about how students choose. Every parameter is declared in CFG or calibration.json.

Key features:
  * Choice set = every available, capacity-feasible design (127,440 per scenario), including
    designs that breach the brief (latency > 150 ms or a Single-AZ database). Breaches are
    discouraged by group-level utility penalties H_LAT and H_SAZ calibrated so that, in arm A
    at the planning ICC, 3% of submissions breach the latency limit and 5% choose Single-AZ.
  * Primary outcome Y = service-matched carbon regret with the worst-score breach rule
    (endpoint.py). Co-outcomes: log G, log C, compliance; secondary: purchase-normalised regret.
  * Optional common-lecture region awareness in all arms: + LAMBDA_A * zR in the signal (zR =
    z-scored log location-based grid factor of the region). Base case 0.

Utility of design j for student i in cluster c and arm a (Gumbel-max = multinomial logit):

    U_ij = -B_COST*zC_j - w_i*S_a,j + H_SPOT*[spot_j] + off_g(j) + eta_c,region(j) + Gumbel
    off_g = H_SAZ*[Single-AZ] + H_LAT*[region RTT > 150 ms]      (constant within a group g)
    S_A = ALPHA*zP + LAMBDA_A*zR
    S_B = S_A + theta*zG          S_C = S_A + C_ATTEN*theta*zG (student SD of kappa x C_SDV_SCALE)
    S_M = S_A + theta*zM          (market-based display, non-randomised projection)
    w_i = clip(kappa_i, 0, W_MAX), kappa_i = MU + u_c + v_i  (team: v averaged over m members)
    eta_c,r = H_DEFAULT*[r = latency-nearest region] + sd_r * xi_c,r

Exact two-stage sampling over groups g = region x AZ mode (24 groups). P(j) = P(g) P(j | g);
P(j | g) does not depend on eta or on the group offsets, so per-group log-sum-exp tables over a
grid of w carry everything (validated in validate_sampler.py).
"""
import os
import numpy as np
import pandas as pd
import endpoint

HERE = os.path.dirname(os.path.abspath(__file__))
DS = os.environ.get('DESIGN_SPACE',
                    os.path.join(HERE, '..', '..', 'design_model', 'results', 'design_space.parquet'))

CFG = dict(
    B_COST=3.0, ALPHA=0.5, MU=1.0, SD_V=0.6,
    C_ATTEN=0.8, C_SDV_SCALE=0.75,
    H_DEFAULT=1.0, H_SPOT=-0.5,
    H_SAZ=-2.0, H_LAT=-3.0,      # placeholders; calibrated values are read from calibration.json
    LAMBDA_A=0.0,
    W_MAX=5.0, W_STEP=0.025, LAT_MS=150,
)
VCPU = {'large': 2, 'xlarge': 4, '2xlarge': 8}
NEAREST = {'USE': 'us-east-1', 'WEU': 'eu-west-3', 'AU': 'ap-southeast-2'}
OUTS = ['Y', 'logG', 'logC', 'comply', 'cleaner', 'Ypn', 'saz', 'latb']


def zs(x):
    return (x - x.mean()) / x.std()


_CACHE = {}


def load_space(scenario='USE', path=DS, cfg=CFG):
    key = (scenario, path, cfg['LAT_MS'])
    if key in _CACHE:
        return _CACHE[key]
    df = pd.read_parquet(path)
    full = df[df.scenario == scenario].reset_index(drop=True)
    ep_full = endpoint.endpoint_arrays(full, cfg['LAT_MS'])
    keep = ep_full['avail']
    d = full[keep].copy()
    for k in ['Y', 'Ypn', 'raw', 'raw_pn', 'comp', 'lat_ok', 'multi']:
        d['_' + k] = ep_full[k][keep]
    d['_grp'] = d.region + '|' + d.az
    d = d.sort_values(['region', 'az'], kind='stable').reset_index(drop=True)
    logC = np.log(d.cost_total.to_numpy()); logG = np.log(d.co2_LB_CCF.to_numpy())
    logM = np.log(d.co2_MB_AMZ.to_numpy())
    web_vcpu = d.web.str.split('.').str[1].map(VCPU).to_numpy()
    db_vcpu = d.db.str.split('.').str[2].map(VCPU).to_numpy()
    multi = d._multi.to_numpy()
    proxy = np.log(d.mean_n.to_numpy() * web_vcpu + db_vcpu * np.where(multi, 2, 1))
    nearest = NEAREST[scenario]
    regions = sorted(d.region.unique())
    groups = list(dict.fromkeys(d._grp))               # sorted by region, az
    gid = d._grp.map({g: k for k, g in enumerate(groups)}).to_numpy()
    starts = np.searchsorted(gid, np.arange(len(groups) + 1))
    g_region = np.array([regions.index(g.split('|')[0]) for g in groups])
    g_saz = np.array([g.endswith('Single-AZ') for g in groups], float)
    rtt = d.groupby('region').rtt_ms.first()
    g_latb = np.array([rtt[g.split('|')[0]] > cfg['LAT_MS'] for g in groups], float)
    gf = (d.op_LB_CCF / d.kwh_total).groupby(d.region).first()
    clean_regions = sorted(gf[gf < 0.5 * gf[nearest]].index.tolist())
    cleaner = d.region.isin(clean_regions).to_numpy().astype(float)
    zR = zs(np.log(d.region.map(gf).to_numpy()))
    sp = dict(d=d, logC=logC, logG=logG, logM=logM, proxy=proxy,
              Y=d._Y.to_numpy(), Ypn=d._Ypn.to_numpy(), raw=d._raw.to_numpy(),
              comply=d._comp.to_numpy().astype(float), saz=(~multi).astype(float),
              latb=(~d._lat_ok.to_numpy()).astype(float), cleaner=cleaner,
              spot=(d.purchase == 'spot').to_numpy().astype(float),
              rmax=ep_full['rmax'], rmax_pn=ep_full['rmax_pn'],
              clean_regions=clean_regions, nearest=nearest, regions=regions,
              groups=groups, gid=gid, starts=starts, g_region=g_region, g_saz=g_saz, g_latb=g_latb,
              near_idx=regions.index(nearest), zC=zs(logC), zG=zs(logG), zM=zs(logM), zP=zs(proxy),
              zR=zR, grid_factor=gf.to_dict(), rtt=rtt.to_dict(), n_full=len(full))
    _CACHE[key] = sp
    return sp


def signal(sp, arm, theta, cfg=CFG):
    a = cfg['ALPHA'] * sp['zP'] + cfg['LAMBDA_A'] * sp['zR']
    if arm == 'A' or theta == 0:
        return a
    if arm == 'B':
        return a + theta * sp['zG']
    if arm == 'C':
        return a + cfg['C_ATTEN'] * theta * sp['zG']
    if arm == 'M':
        return a + theta * sp['zM']
    raise ValueError(arm)


def sd_v(arm, theta, cfg=CFG, team=1):
    s = cfg['SD_V'] * (cfg['C_SDV_SCALE'] if (arm == 'C' and theta > 0) else 1.0)
    return s / np.sqrt(team)


def wgrid(cfg=CFG):
    return np.round(np.arange(0, cfg['W_MAX'] + 1e-9, cfg['W_STEP']), 10)


def eta_base(sp, cfg=CFG):
    e = np.zeros(len(sp['regions'])); e[sp['near_idx']] = cfg['H_DEFAULT']
    return e


def g_offset(sp, cfg=CFG):
    return cfg['H_SAZ'] * sp['g_saz'] + cfg['H_LAT'] * sp['g_latb']


def tables(sp, S, cfg=CFG, want_cdf=True):
    """Per-group tables over the w grid (group offsets and eta NOT included).
    L [nw, G]; MOM [len(OUTS), nw, G, 2] within-group mean and variance; CDF [nw, n] float32."""
    W = wgrid(cfg); st = sp['starts']; G = len(st) - 1; n = len(sp['Y'])
    X = np.stack([sp[k] for k in OUTS]); X2 = X ** 2
    L = np.empty((len(W), G)); MOM = np.empty((len(OUTS), len(W), G, 2))
    CDF = np.empty((len(W), n), dtype=np.float32) if want_cdf else None
    b = -cfg['B_COST'] * sp['zC'] + cfg['H_SPOT'] * sp['spot']
    for blk in range(0, len(W), 25):
        ws = W[blk:blk + 25]
        V = b[None, :] - ws[:, None] * S[None, :]
        for g in range(G):
            sl = slice(st[g], st[g + 1])
            Vr = V[:, sl]; mx = Vr.max(1, keepdims=True)
            P = np.exp(Vr - mx); s = P.sum(1, keepdims=True)
            L[blk:blk + len(ws), g] = (mx + np.log(s))[:, 0]
            P /= s
            m = P @ X[:, sl].T; m2 = P @ X2[:, sl].T
            MOM[:, blk:blk + len(ws), g, 0] = m.T
            MOM[:, blk:blk + len(ws), g, 1] = np.maximum(m2 - m ** 2, 0).T
            if want_cdf:
                C = np.cumsum(P, axis=1); C /= C[:, -1:]
                CDF[blk:blk + len(ws), sl] = C
    return dict(W=W, L=L, MOM=MOM, CDF=CDF)


def sample(sp, tab, w, eta_rows, rng, cfg=CFG):
    """Designs for students with carbon weights w [n] and cluster region-preference rows
    eta_rows [n, R]. Stage 1 draws a group (region x AZ), stage 2 a design within it."""
    g = np.clip(np.rint(w / cfg['W_STEP']).astype(int), 0, len(tab['W']) - 1)
    lg = tab['L'][g] + g_offset(sp, cfg)[None, :] + eta_rows[:, sp['g_region']]
    lg -= lg.max(1, keepdims=True)
    pr = np.exp(lg); pr /= pr.sum(1, keepdims=True)
    cr = np.cumsum(pr, 1)
    r = (rng.random(len(w))[:, None] > cr).sum(1)
    r = np.minimum(r, pr.shape[1] - 1)
    st = sp['starts']; U = rng.random(len(w))
    out = np.empty(len(w), dtype=np.int64)
    CDF = tab['CDF']
    for i in range(len(w)):
        a, b = st[r[i]], st[r[i] + 1]
        k = np.searchsorted(CDF[g[i], a:b], U[i], side='right')
        out[i] = a + min(k, b - a - 1)
    return out


def util(sp, S, w, cfg=CFG):
    return (-cfg['B_COST'] * sp['zC'] + cfg['H_SPOT'] * sp['spot'] - w * S
            + g_offset(sp, cfg)[sp['gid']])


def eta_design(sp, eta):
    return eta[sp['g_region'][sp['gid']]]
