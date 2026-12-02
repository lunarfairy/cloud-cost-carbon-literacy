# Cloud Cost and Carbon Literacy

Decision-space cost and carbon model, feedback-tool fitness audit, and cluster-randomised trial design simulation for undergraduate cloud-architecture assessment.

## Repository Layout

- `design_model/`: Three-tier AWS cost and carbon decision-space model (129,600 designs per user scenario), single-design/paired calculator (`code/cc_calc.py`), worked instructor cases (`instructor/`, `docs/instructor_guide.md`), frozen input snapshots (`data/`), tidy summary tables (`results/`), and plotting scripts for Figures 1–2 and Supplementary Figures S1–S3 (`code/figures.py`).
- `tool_audit/`: Structured fitness audit of 16 cost and carbon feedback tools across 19 tool-modes (`codebook.md`, `tool_audit.csv`, `decision_matrix.csv`, `c8_by_coder.csv`, `adjudication_log.csv`, `candidate_log.csv`, `human_ratings_template.csv`), hands-on benchmark scripts and outputs (`boavizta_benchmark.json`, `scripts/boavizta_bench.py`, `scripts/cli_bench.py`), and summary/reliability reproduction (`scripts/summarize_audit.py`).
- `trial_sim/`: Preregistration-ready three-arm cluster-randomised trial protocol, justification codebook, unassisted transfer task (`docs/`), ADEMP Monte Carlo simulation and estimators (`code/`), aggregated simulation tables (`results/`), and Figure 3 plotting script (`code/make_figure.py`).

## Environment and Installation

Requires Python 3.11+ with dependencies pinned in `requirements.txt`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the Calculator and Regenerating Figures and Tables

### 1. Cost and Carbon Calculator (`cc_calc.py`)

Evaluate a single three-tier design (or compare two designs via `Calculator.compare`) under all accounting conventions and conditional Monte Carlo parameter intervals:

```bash
python design_model/code/cc_calc.py \
  --region us-east-1 --web m6i.large --policy tt60 --purchase commit1y \
  --db db.m6i.large --az Multi-AZ --s3 std --cdn 1 \
  --scenario USE --threshold 150 --availability HA --draws 1000 --arm C \
  --json outputs/calc_example.json --markdown outputs/calc_example.md
```

### 2. Regenerate Figures (Figures 1–3 and Supplementary Figures S1–S3)

Generate publication PDF and 300 dpi PNG figures directly from the packaged tidy summary tables:

```bash
python design_model/code/figures.py --out-dir outputs/figures
python trial_sim/code/make_figure.py --out-dir outputs/figures
```

Outputs written to `outputs/figures/`:
- `fig1_pareto.{pdf,png}` (Figure 1: annual cost vs location-based carbon and Pareto frontiers)
- `fig2_levers.{pdf,png}` (Figure 2: single-lever cost and carbon effects by lever class)
- `fig3_trial.{pdf,png}` (Figure 3: trial Holm power, naive OLS vs LMM Type I error, and H3 transfer-task power)
- `figS_cdn_breakeven.{pdf,png}` (Supplementary Figure S1 / S2-1: CDN paired comparison and break-even omitted footprint)
- `figS_processor_surface.{pdf,png}` (Supplementary Figure S2 / S2-2: Graviton2 vs Intel Ice Lake allocation surface)
- `figS_mc_headline.{pdf,png}` (Supplementary Figure S3 / S2-3: 500-draw joint coefficient Monte Carlo distributions)

### 3. Regenerate Summary Tables, Audit Metrics, and Worked Materials

```bash
# Table 2 rank correlation (Kendall tau_b) and untied reversal shares
python design_model/code/compute_table2.py --out outputs/table2_summary.json

# Worked arm A/B/C displays, fixed-region Sydney case, and re-ranking exercise
python design_model/code/make_instructor_module.py --draws 1000 --out-dir outputs/instructor

# Study 2 derived C8 coverage scores, weighted kappa, and Table 3 summary
python tool_audit/scripts/summarize_audit.py --out-dir outputs/tool_audit

# Rebuild Study 3 summary JSON and protocol/codebook/transfer documents from aggregated simulation outputs
python trial_sim/code/run_all.py --skip-sim
```

### 4. Full Re-evaluation Pipelines

```bash
# Re-evaluate all 388,800 design-space rows and Monte Carlo draws from raw snapshots
python design_model/code/run_all.py --draws 4000 --shards 8 --mc-draws 500 --mc-shards 16

# Re-run full Study 3 ADEMP trial and H3 cluster simulations across K worker processes
python trial_sim/code/run_all.py 16
```

## Parameters, Inputs, and Outputs

- **Design-space factorial (`design_model/code/config.py`, `model.py`)**: 12 AWS regions x 15 EC2 web instance types (`m6i`, `m6a`, `m6g`, `t3`, `c6i` across `large`, `xlarge`, `2xlarge`) x 5 scaling policies (`static`, `tt40`, `tt60`, `tt75`, `sched`) x 3 purchase options (`od`, `commit1y`, `spot`) x 4 RDS PostgreSQL classes x 2 AZ modes (`Single-AZ`, `Multi-AZ`) x 3 S3 storage classes (`std`, `ia_lifecycle`, `intelligent`) x 2 CDN settings (`0`, `1`) = 129,600 designs per user geography (`USE`, `WEU`, `AU`; 388,800 total rows in `design_model/results/design_space.parquet`). Fixed demand seed `SEED = 20261105`.
- **Tool audit (`tool_audit/`)**: 177 tool-mode x criterion rows (`C1`–`C8`) in `tool_audit.csv`, 147 decision-coverage cells (`D1`–`D7`, coded `E/A/Z/N/U`) in `decision_matrix.csv`, and blank human verification sheet in `human_ratings_template.csv`.
- **Trial simulation (`trial_sim/`)**: Service-matched carbon regret endpoint (`code/endpoint.py`), multinomial logit student choice model calibrated to `ICC in {0.05, 0.10, 0.20}` and uptake `theta in {0.2822, 0.4662, 0.6433}` (`results/calibration.json`), REML linear mixed model and CR2 estimators (`code/est.py`), and aggregated operating characteristics (`results/holm.csv`, `results/trial_results.csv`, `results/h3_power.csv`). No human-participant data are included.

## Data Sources

- **Cloud pricing (`design_model/data/raw/aws/`)**: Public AWS price-list bulk unit maps (EC2 On-Demand, Compute and EC2 Instance Savings Plans, Spot, RDS PostgreSQL, S3, Application Load Balancer, Data Transfer, CloudFront; snapshot `2026-11-05`).
- **Carbon coefficients (`design_model/data/raw/`, `data/derived/`, `data/documentary_sources.csv`)**: Cloud Carbon Footprint (`cloud-carbon-footprint` and `cloud-carbon-coefficients`), Boavizta (`boaviztapi` v2.5.0 archetypes, electricity mixes, and pre-extracted `boavizta_embodied_2p5p0.csv`), Google Cloud Regional Carbon Info (2025 annual grid carbon intensity), Association of Issuing Bodies European Residual Mixes (2025), Green-e Residual Mix Emissions Rates (2025), and Australian National Greenhouse Accounts residual-mix factor (2025).

## License

MIT License (see `LICENSE`). Third-party source snapshots in `design_model/data/raw/` retain the terms of their respective upstream projects and publishers.
