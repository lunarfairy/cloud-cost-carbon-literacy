"""Population (true) quantities of the generative choice model.

Integrates over v_i with 40-node Gauss-Hermite quadrature and over cluster effects (u_c, xi_c)
by Monte Carlo with N_CLUSTERS draws and a fixed seed (common random numbers across arms).
Group (region x AZ) offsets H_SAZ/H_LAT enter the stage-1 logits.
"""
import numpy as np
import model
from model import CFG, OUTS

VX, VW = np.polynomial.hermite_e.hermegauss(40); VW = VW / VW.sum()
N_CLUSTERS = 40000
SEED = 20261106


def _interp(W, A, w):
    f = np.clip(w / (W[1] - W[0]), 0, len(W) - 1 - 1e-9)
    i = np.floor(f).astype(int); t = (f - i)[..., None]
    return (1 - t) * A[..., i, :] + t * A[..., i + 1, :]


def pop(sp, tab, sd_u, sd_r, sd_v, cfg=CFG, n_clusters=N_CLUSTERS, seed=SEED, outs=OUTS,
        chunk=10000):
    """Population mean, total variance, between-cluster variance and ICC of each outcome."""
    rng = np.random.default_rng(seed)
    R = len(sp['regions'])
    u = rng.standard_normal(n_clusters); xi = rng.standard_normal((n_clusters, R))
    eta0 = model.eta_base(sp, cfg); off = model.g_offset(sp, cfg); gr = sp['g_region']
    idx = [OUTS.index(o) for o in outs]
    Ec = {o: [] for o in outs}; E2c = {o: [] for o in outs}
    for c0 in range(0, n_clusters, chunk):
        sl = slice(c0, c0 + chunk)
        eta = (eta0[None, :] + sd_r * xi[sl])[:, gr] + off[None, :]          # [C, G]
        w = np.clip(cfg['MU'] + sd_u * u[sl, None] + sd_v * VX[None, :], 0, cfg['W_MAX'])
        L = _interp(tab['W'], tab['L'], w) + eta[:, None, :]
        L -= L.max(-1, keepdims=True); P = np.exp(L); P /= P.sum(-1, keepdims=True)
        for k, name in zip(idx, outs):
            m = _interp(tab['W'], tab['MOM'][k, :, :, 0], w)
            s2 = _interp(tab['W'], tab['MOM'][k, :, :, 1], w)
            mi = (P * m).sum(-1); m2i = (P * (s2 + m ** 2)).sum(-1)
            Ec[name].append(mi @ VW); E2c[name].append(m2i @ VW)
    out = {}
    for name in outs:
        e = np.concatenate(Ec[name]); e2 = np.concatenate(E2c[name])
        mean = e.mean(); between = e.var(); within = (e2 - e ** 2).mean()
        out[name] = dict(mean=float(mean), var=float(between + within), between=float(between),
                         icc=float(between / (between + within)))
    return out
