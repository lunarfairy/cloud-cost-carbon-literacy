"""Reproduce Study 3 trial-design results:
    python trial_sim/code/run_all.py [N_SHARDS] [--skip-sim] [--fig-dir PATH]

Steps:
  1. validate_est.py                  estimator checks vs statsmodels and brute-force CR2
  2. endpoint_audit.py                primary-endpoint rules on the full grid
  3. anchors.py, transfer_numbers.py  model numbers for the codebook and the transfer task
  4. calibrate.py                     breach penalties H_SAZ/H_LAT and cluster SDs
  5. validate_sampler.py              group sampler vs exact Gumbel-max sampling
  6. truth.py x N, merge              population estimands (quadrature + 40,000-cluster CRN Monte Carlo)
  7. sim.py x N_SHARDS                trial replications (290,000 replications across 9 families)
  8. h3_sim.py x N, merge             H3 transfer-task power (4,096,000 replications across 3,840 cells)
  9. aggregate.py, make_numbers.py, make_docs.py (plus make_figure.py if --fig-dir is passed)
Input: ../../design_model/results/design_space.parquet (or env DESIGN_SPACE).
"""
import argparse
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ENV = dict(os.environ, OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
           PYTHONPATH=HERE + os.pathsep + os.environ.get('PYTHONPATH', ''))


def run(script, *args):
    subprocess.run([PY, '-B', os.path.join(HERE, script), *map(str, args)], check=True, env=ENV)


def shards(script, K, *extra):
    ps = [subprocess.Popen([PY, '-B', os.path.join(HERE, script), str(k), str(K), *extra], env=ENV)
          for k in range(K)]
    if any(p.wait() != 0 for p in ps):
        raise SystemExit(f'shard failure in {script}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('shards', nargs='?', type=int, default=16)
    ap.add_argument('--skip-sim', action='store_true', help='Reuse archived simulation tables and rebuild numbers and docs')
    ap.add_argument('--fig-dir', default=None, help='Optional output directory to render fig3_trial.{pdf,png}')
    args = ap.parse_args()
    K = args.shards
    run('validate_est.py'); run('endpoint_audit.py'); run('anchors.py'); run('transfer_numbers.py')
    if not args.skip_sim:
        run('calibrate.py'); run('validate_sampler.py')
        shards('truth.py', min(K, 8)); run('truth.py', 'merge')
        shards('sim.py', K)
        shards('h3_sim.py', min(K, 10)); run('h3_sim.py', 'merge')
    if glob.glob(os.path.join(HERE, '..', 'results', 'shards', 'shard_*.parquet')):
        run('aggregate.py')
    run('make_numbers.py')
    if args.fig_dir:
        run('make_figure.py', '--out-dir', args.fig_dir)
    run('make_docs.py')
