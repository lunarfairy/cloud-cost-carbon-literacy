"""Figure 3: (a) three-arm Holm power for H1 (B-A) and H2 (C-A) by number of randomisation
units J and planning ICC, at the middle uptake level; (b) Type I error of naive OLS vs the LMM
(three-arm, B-A, null); (c) H3 power on the transfer task (C vs A, LMM on the binary code).
Greyscale-safe, no in-figure titles. Usage: python trial_sim/code/make_figure.py [--out-dir PATH]
Output: <out-dir>/fig3_trial.pdf, <out-dir>/fig3_trial.png
"""
import argparse, json, os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, '..', 'results')

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.labelsize': 8,
                     'xtick.labelsize': 7, 'ytick.labelsize': 7, 'legend.fontsize': 7,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.8,
                     'pdf.fonttype': 42, 'ps.fonttype': 42})
ICCS = [0.05, 0.10, 0.20]
STY = {0.05: dict(color='0.0', ls='-'), 0.10: dict(color='0.35', ls='--'), 0.20: dict(color='0.6', ls=':')}


def letter(ax, s):
    ax.text(-0.16, 1.04, s, transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom')


def main(out_dir=None, h3_cfg=None):
    out_dir = out_dir or os.path.abspath(os.path.join(HERE, '..', '..', 'outputs', 'figures'))
    os.makedirs(out_dir, exist_ok=True)
    cal = json.load(open(os.path.join(RES, 'calibration.json')))
    th_mid = cal['thetas'][1]
    h = pd.read_csv(os.path.join(RES, 'holm.csv'))
    s = pd.read_csv(os.path.join(RES, 'trial_results.csv'))
    h3 = pd.read_csv(os.path.join(RES, 'h3_power.csv'))
    rec = json.load(open(os.path.join(RES, 'h3_figure_cfg.json'))) if h3_cfg is None else h3_cfg
    fig, axs = plt.subplots(1, 3, figsize=(7.1, 2.55), gridspec_kw=dict(wspace=0.38))
    # a
    ax = axs[0]
    m = h[h.fam.isin([0, 8]) & np.isclose(h.theta, th_mid)]
    for icc in ICCS:
        g = m[np.isclose(m.icc_target, icc)].sort_values('J')
        ax.plot(g.J, g.H1, marker='o', ms=3.5, lw=1.2, **STY[icc])
        ax.plot(g.J, g.H2, marker='o', ms=3.5, lw=1.2, mfc='white', **STY[icc])
    ax.axhline(0.8, color='0.75', lw=0.7, zorder=0)
    ax.set_xscale('log'); ax.set_xticks([30, 60, 120, 240, 360]); ax.set_xticklabels(['30', '60', '120', '240', '360'])
    ax.minorticks_off(); ax.set_ylim(0, 1.02); ax.set_xlim(26, 420)
    ax.set_xlabel('Randomisation units, J (log scale)'); ax.set_ylabel('Holm power, middle uptake')
    hdl = [Line2D([], [], **STY[i], lw=1.2, label=f'ICC {i:.2f}') for i in ICCS]
    hdl += [Line2D([], [], color='0.2', marker='o', ls='none', ms=3.5, label='H1 (B vs A)'),
            Line2D([], [], color='0.2', marker='o', mfc='white', ls='none', ms=3.5, label='H2 (C vs A)')]
    ax.legend(handles=hdl, frameon=False, loc='upper left', handlelength=2.2, borderaxespad=0.2, fontsize=6.5)
    letter(ax, 'a')
    # b
    ax = axs[1]
    n = s[(s.fam == 0) & (s.theta == 0) & (s.contrast == 'B-A') & (s.outcome == 'Y')]
    for icc in ICCS:
        g = n[np.isclose(n.icc_target, icc) & (n.method == 'ols')].sort_values('J')
        ax.errorbar(g.J, g.rej, yerr=1.96 * g.rej_mcse, marker='s', ms=3, lw=1.0, capsize=0, **STY[icc])
    g = n[n.method == 'lmm'].groupby('J').rej.agg(['min', 'max']).reset_index()
    ax.fill_between(g.J, g['min'], g['max'], color='0.8', lw=0, zorder=0)
    ax.axhline(0.05, color='0.4', lw=0.7)
    ax.set_xticks([30, 45, 60, 90, 120]); ax.set_xlim(24, 126); ax.set_ylim(0, 0.8)
    ax.set_xlabel('Randomisation units, J'); ax.set_ylabel('Type I error (B vs A, null)')
    hdl = [Line2D([], [], marker='s', ms=3, **STY[i], lw=1.0, label=f'Naive OLS, ICC {i:.2f}') for i in ICCS]
    hdl += [matplotlib.patches.Patch(color='0.8', label='LMM, all ICCs (range)')]
    ax.legend(handles=hdl, frameon=False, loc='upper right', borderaxespad=0.1, fontsize=6.5)
    letter(ax, 'b')
    # c
    ax = axs[2]
    q = h3[(h3.alloc == '3arm') & (h3.contrast == 'C-A') & np.isclose(h3.p0, rec['p0']) &
           np.isclose(h3.icc, rec['icc']) & np.isclose(h3.sens, rec['sens']) & np.isclose(h3.spec, rec['spec']) &
           np.isclose(h3.miss, rec['miss'])]
    grey = {0.08: ('0.6', ':'), 0.12: ('0.4', '-.'), 0.16: ('0.2', '--'), 0.20: ('0.0', '-')}
    for dl, (c, ls) in grey.items():
        g = q[np.isclose(q.delta, dl)].sort_values('J')
        ax.plot(g.J, g.rej05, marker='^', ms=3.5, lw=1.2, color=c, ls=ls, label=f'+{int(round(dl * 100))} pp')
    ax.axhline(0.8, color='0.75', lw=0.7, zorder=0)
    ax.set_xticks([30, 45, 60, 90, 120]); ax.set_ylim(0, 1.02); ax.set_xlim(24, 126)
    ax.set_xlabel('Randomisation units, J'); ax.set_ylabel('H3 power, transfer task (C vs A)')
    ax.legend(frameon=False, loc='lower right', title='True difference', title_fontsize=6.5, fontsize=6.5, borderaxespad=0.2)
    letter(ax, 'c')
    fig.subplots_adjust(left=0.065, right=0.985, bottom=0.17, top=0.93)
    for ext in ['pdf', 'png']:
        fig.savefig(os.path.join(out_dir, f'fig3_trial.{ext}'), dpi=300)
    print('figure written to', out_dir)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out-dir', default=os.path.abspath(os.path.join(HERE, '..', '..', 'outputs', 'figures')))
    main(ap.parse_args().out_dir)
