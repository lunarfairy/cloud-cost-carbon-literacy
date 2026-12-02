# Preregistration-ready protocol (not yet registered): a three-arm cluster-randomised trial of design-time carbon feedback in a cloud-architecture design assessment

**Status.** Preregistration-ready protocol (**not yet registered**). No registry record, registration date or registration number exists; the fields to be completed at registration are listed in §13. No student data have been collected. Every number in §4 and §6–§8 is generated from `results/numbers_trial.json` by `code/make_docs.py`; nothing in this document reports trial results.


---

## 1. Study information

**1.1 Title.** Does showing carbon estimates while students design change the carbon footprint of their designs and their unassisted reasoning? A three-arm cluster-randomised trial of design-time cost and carbon feedback in an undergraduate cloud-architecture assessment.

**1.2 Background.** In the final stage of an undergraduate cloud computing course, students redesign, price and justify a three-tier AWS web architecture (EC2 Auto Scaling behind an Application Load Balancer, RDS, S3 and optionally CloudFront) for users in one geography. Current practice gives cost feedback only. In the modelled design space (US-East users, 150 ms, Multi-AZ database), region choice dominates location-based carbon but is invisible to cost-only feedback and to market-based carbon.

**1.3 Arms.**

- **A — cost only** (current practice): annual cost by service and in total.
- **B — cost + carbon point estimate:** as A, plus annual location-based carbon (CCF method incl. embodied emissions), in total and by tier.
- **C — cost + carbon package:** as B, plus a 90% interval for carbon and cost **and** a fixed accounting-basis and boundary disclosure. Arm C is a **bundled package**: the trial cannot separate the contribution of the intervals from that of the disclosure, and no claim about either component alone will be made.

**1.4 Hypotheses and the claim each contrast supports.**

| ID | Hypothesis | Outcome (unit) | Contrast | Claim it supports | Status |
|---|---|---|---|---|---|
| H1 | Arm B students submit designs with lower service-matched carbon regret than arm A | Y_ij (student or team submission) | β_B < 0 (B − A) | **Assisted performance**: a carbon point estimate in the tool changes what students submit | Confirmatory, primary family |
| H2 | Arm C students submit designs with lower service-matched carbon regret than arm A | Y_ij | β_C < 0 (C − A) | **Assisted performance** with the bundled package | Confirmatory, primary family |
| H3 | A higher proportion of arm C students than arm A students show carbon-integrated relational reasoning on the common transfer task | T_ij = 1[SOLO ≥ 3 and C-INT = 1] (individual) | C − A > 0 in P(T = 1) | **Unassisted transfer**: the package changes how students reason when no tool is present | Confirmatory, separate secondary family (not co-primary); confirmatory only if J ≥ 90 units and the binary agreement criterion (codebook §6) is met, otherwise exploratory |

- **Primary family (H1, H2):** two-sided tests, Holm's procedure at familywise α = 0.05 (smaller p compared with 0.025; if rejected, larger p with 0.05). A hypothesis is supported only if it is rejected **and** the estimate is negative.
- **H3:** tested alone, two-sided α = 0.05, as a separate confirmatory family; it does not change the error rate of the primary family and is not gated by it. If fewer than 90 units are randomised, or the coders do not reach α ≥ 0.70 at the binary threshold, H3 is reported as exploratory.
- **Estimated, not tested:** C − B on Y (precision of the difference between the two feedback arms, reported with its 95% CI and compared with the minimal detectable difference of §7); C − B on T (key secondary contrast: added value of intervals and disclosure for unassisted reasoning); co-outcomes (§4.3).
- **Why C vs A for H3.** (i) It is the contrast that survives the two-arm contingency (§3.3); (ii) the transfer task gives every arm the same accounting information, so the comparison with cost-only practice is the policy-relevant one for adopting the package; (iii) it is better powered than C vs B, whose expected difference is smaller (planning assumption: B gains half of C's difference; §7.7). C vs B on T is estimated with its CI and is not tested.

---

## 2. Design plan

**2.1 Study type.** Parallel-group, three-arm, superiority, cluster-randomised trial; 1:1:1 allocation of randomisation units, stratified by campus × time slot.

**2.2 Units (consistent with the simulation, §6 and §7.6).**

- **Randomisation unit = tutor.** All lab or tutorial sections taught by one tutor in the final course stage form one randomisation unit and receive the same arm; this prevents contamination through the tutor. The analysis cluster is the randomisation unit. The planning target J counts **randomisation units**, not sections. Where tutors teach two sections, J units correspond to about 2J sections (simulation family TUTOR: sections merged in pairs, half of the between-section variance shared within the tutor).
- **Observation for Y and co-outcomes.** One mapped design per submission: the student, or the team at sites that run the stage as a team project. Team size is recorded; a team-based unit contributes about one third as many observations (simulation family TEAM, team size 3).
- **Observation for the transfer task (H3).** Always the individual student, including at team-project sites.

**2.3 Masking.** Students know which tool they use but are not told the hypotheses or the other arms until the debrief. Tutors cannot be masked; they receive arm-specific tool training and a script. Y and the co-outcomes are computed by script from the decision table. Coders are masked to arm; arm-revealing content may remain in assisted rationales but not in transfer-task answers, which are written without the arm's tool. The analyst works with recoded arm labels (X/Y/Z) until the primary analysis code has run and its output is frozen.

**2.4 Randomisation.** An independent statistician randomises after the enrolment deadline, once tutor assignments are fixed, using permuted blocks of 3 (or 6 when a stratum has six or more units) within strata and `numpy.random.default_rng(<registered seed>)`. The seed and allocation list are deposited in a time-stamped sealed file before allocation. Strata with fewer than three units are merged with the neighbouring time slot on the same campus by a rule fixed before allocation.

**2.5 Arms and fidelity.** All arms use the same course web tool and the same frozen price and coefficient snapshot as the modelled design space. Fidelity measures: tool logs (recalculations, distinct designs evaluated, time with the carbon panel visible), a three-item manipulation check, and a tutor checklist. Fidelity data are reported by arm and are not used to exclude students.

**2.6 Common elements and grading brief.**

- All arms receive the same lecture on the Well-Architected pillars, including Sustainability (region selection is part of that lecture; the simulation tests non-zero region awareness in all arms, §7.5).
- **All arms receive the same brief, which asks every student to justify the design against both economic (cost) and environmental (carbon/energy) criteria** as well as the stated latency and availability requirements. Arm A students therefore must also address carbon, without a tool estimate.
- The rubric grades compliance with the requirements and the quality of the justification. **It does not award marks for low carbon, for carbon numbers, or for the transfer task** (completion credit only), so no arm is advantaged in grading.
- After the transfer task, all students get the arm-C tool and a debrief.

---

## 3. Sampling plan

**3.1 Setting and eligibility.** Undergraduate Cloud Computing courses whose final assessment stage is the three-tier redesign; randomisation units (tutors) with at least 8 enrolled students; all enrolled students, with opt-out consent for research use (§10).

**3.2 Sample size.** The target is **J = 120 randomisation units (tutors), 40 per arm**, about 2,700 students at a mean of 22.5 per unit, recruited across campuses and course offerings. This is the largest J judged feasible; it is set by H3 (80% power for a +12 pp difference under the planning scenario, §7.7), **not** by H1/H2. At J = 120 and the planning ICC 0.10, Holm power for the middle uptake level is only 0.29 (H1) and 0.23 (H2); the trial is adequately powered for H1 only if uptake is high and the ICC is about 0.05 (0.83). Non-rejection of H1/H2 will therefore be reported with CIs (expected half-width ±0.094 log units) and will not be read as evidence of no effect.

**3.3 Contingency (A vs C).** If fewer than **90 units** are projected at the recruitment deadline, the trial runs with two arms (A vs C, 1:1), decided before any allocation. H2 becomes the sole primary hypothesis (two-sided α = 0.05) and H1 is dropped; H3 (C vs A) is unchanged, while C − B estimates are lost. Simulated A-vs-C power (§7.4; ICC 0.10, middle uptake) is 0.22 at J = 60 and 0.17 at J = 45 for H2, and H3 power (+12 pp) is 0.78 and 0.65. The threshold is set at 90 units because at every simulated J the two-arm test of C − A has about twice the power of H2 in the three-arm design (§7.4), and below 90 units the three-arm design cannot support H3 confirmatorily (§7.7).

**3.4 Stopping.** No interim efficacy analyses. Recruitment closes when the target is randomised or at the registered deadline.

---

## 4. Variables

### 4.1 Mapping submissions to the model

Each decision table records region; web instance family and size; scaling policy; purchase option; database class and AZ mode; S3 storage class; CDN on/off. It is matched to its design in the frozen grid (12 regions × 15 instance types × 5 scaling policies × 3 purchase options × 8 database options × 3 storage classes × 2 CDN settings = 129,600 designs per user scenario). Off-grid choices map to the nearest level by fixed rules (same family class and nearest vCPU count; target-tracking thresholds rounded to 40, 60 or 75%; any commitment product → 1-year commitment) and are flagged. Cost and carbon are taken from the model, never from the student's own calculation.

### 4.2 Primary outcome: service-matched carbon regret

Notation: student (or team) i in randomisation unit j submits design d_ij. G(d) is annual location-based carbon (CCF coefficients, including embodied emissions) and C(d) annual cost. Let F be the set of **brief-compliant** designs: available in the region, meeting the model's capacity rule, round-trip time ≤ 150 ms from the users, and a **Multi-AZ** database. For a compliant submission

  Y_ij = log G(d_ij) − min{ log G(d) : d ∈ F, C(d) ≤ C(d_ij) }.

Because d_ij ∈ F is in its own comparator set, Y_ij ≥ 0 and the comparator set is never empty. Y = 0 means no compliant design that costs no more emits less. A difference of δ in mean Y corresponds to a 100(e^δ − 1)% change in the ratio of a submission's carbon to the lowest carbon attainable at its cost under the brief.

**Scoring rules (pre-specified, implemented in `code/endpoint.py::score` and tested in `results/endpoint_audit.json`).**

| Rule | Submission | Y | Co-outcomes |
|---|---|---|---|
| S1 | Mapped and brief-compliant | Y_ij as above | log G, log C, compliance = 1 |
| S2 | Breaches the brief (latency, Single-AZ, unavailable region or capacity), mapped or judged by the grader's brief checklist when unmappable | **R_MAX**, the largest Y of any compliant design in the frozen grid for the scenario (US-East 2.3005; Western Europe 2.9173; Australia 1.0787) | log G and log C of the mapped design; compliance = 0; breach type recorded |
| S3 | Compliant (by grader checklist) but unmappable | Missing; primary analysis under missing at random given arm, stratum and unit | Compliance = 1; log G, log C missing |
| S4 | Not submitted | Missing (treatment-policy is undefined without a design) | Missing |

Properties verified on the full grid: (i) a breach can never score better than **any** compliant design, because R_MAX ≥ every compliant Y (checked in all three user scenarios); (ii) a breach that is cheaper than every compliant design (empty comparator set) needs no separate rule; (iii) no compliant submission can score below 0.

Without the rule, raw service-matched regret would be negative for 772 of 90720 breaching US-East designs (minimum -1.6212) and undefined (empty comparator) for 885.

**What the endpoint measures, and its limits.** For 99.5% of compliant US-East designs the cost constraint does not bind: every design costing at least USD 6124.18 has the global compliant minimum (27.085 kgCO2e) in its comparator set, so for those designs Y = log G − log G_min. Among compliant submissions, Y is therefore almost a shifted log carbon; the endpoint's distinctive content is (a) the explicit service-matched benchmark and (b) the breach rule, which makes the endpoint a composite of carbon and brief compliance.

**Purchase option alone.** Purchase option never changes modelled carbon but changes cost, and therefore the comparator set. Across the 12240 compliant US-East configurations that differ only in purchase option, switching from on-demand to a 1-year commitment lowers Y in 175 (1.4%; median change when it changes 0.2255 log units, largest drop -1.3213); on-demand to spot changes Y in none. Western Europe: 115 of 12240; Australia: 88 of 3600. A purchase-normalised regret (all costs at on-demand prices, so purchase option cannot change the comparator set) is a pre-specified sensitivity outcome; it equals Y for 99.6% of available US-East designs (mean absolute difference 0.0015).

**Estimand (ICH E9(R1)).** Population: students enrolled in the final course stage at participating campuses. Variable: Y with rules S1–S4. Intercurrent events: non-use of the tool — treatment policy; withdrawal before submission — Y not defined (while-enrolled). Summary measure: difference in mean Y between arms (submission level), reported on the log scale and as a percent change 100(e^δ − 1). Negative values favour the feedback arm.

### 4.3 Co-outcomes (always reported next to Y)

1. **Log realised carbon**, log G(d_ij), location-based CCF incl. embodied — the physical-footprint outcome, purchase-invariant; reported as log difference and percent change in geometric-mean carbon.
2. **Log cost**, log C(d_ij); log difference and percent change in geometric-mean cost.
3. **Brief compliance** (0/1), with breach type (latency, Single-AZ); risk difference in percentage points.

### 4.4 Transfer-task outcomes (H3 and secondary)

The common, unassisted transfer task (`transfer_task.md`) is completed individually by all students after submission and before debrief, with the same information sheet (both accounting estimates as text) in every arm. Coding follows `codebook.md`.

- **H3 outcome:** T_ij = 1 if the holistic SOLO level of the transfer answers is **≥ 3** and carbon is one of the linked criteria (C-INT = 1); else 0.
- **Secondary:** SOLO (0–4); D1 direction, D2 estimate accuracy against the frozen model, D3 why a ranking changes, D4 accounting basis and boundary, D5 justified departure (0–2 each); C-ACC, C-UNC, C-TRD.

### 4.5 Other secondary outcomes

Cleaner-region choice (grid factor below half that of the latency-nearest region); purchase-normalised regret; Y under alternative accounting methods (Boavizta and 2025-grid location-based; partial and full market-based) — exploratory; codes of the assisted rationale (SOLO, C-INT, C-EST, C-ACC, C-UNC, C-TRD, OPT, QNT).

### 4.6 Covariates

Stratum (always); prior attainment (prerequisite grade, standardised within campus; sensitivity only); unit size and team-submission indicator (descriptive; team indicator as a sensitivity covariate).

---

## 5. Analysis plan

### 5.1 Primary analysis (H1, H2)

Y_ij = β_0 + β_B·B_j + β_C·C_j + Σ_s γ_s·Stratum_s + u_j + e_ij, u_j ~ N(0, σ_u²), e_ij ~ N(0, σ_e²), fitted by REML; t reference with J − (number of unit-level fixed parameters) df; two-sided 95% CIs from the same t; Holm across H1 and H2. Estimates are reported on the log scale and as 100(e^β − 1)%, with the estimated ICC. The same model is fitted to each co-outcome (linear probability model for compliance) and reported with 95% CIs, unadjusted for multiplicity.

### 5.2 Pre-specified sensitivity analyses (H1, H2)

1. OLS with arm and stratum fixed effects, CR2 cluster-robust variance and Bell–McCaffrey df.
2. Purchase-normalised regret in place of Y.
3. Compliant submissions only (per-protocol on compliance; not protected by randomisation, interpreted with the compliance co-outcome).
4. Breaches scored by their raw service-matched regret, set to 0 when negative and to R_MAX when the comparator set is empty (shows how much the worst-score rule drives the estimate).
5. Missing Y (S3, S4) imputed as R_MAX (composite) and by multilevel multiple imputation with a delta-adjusted tipping point (+0.05 to +0.30 in arms B and C).
6. Primary model plus prior attainment; plus a team-submission indicator.
7. Y under alternative accounting methods (exploratory).

A naive individual-level OLS ignoring clustering is never used for inference (§7.1).

### 5.3 H3 analysis

Linear-probability random-intercept LMM (REML) for T_ij with arm (three levels) and stratum, t on J − p df, risk difference C − A with 95% CI; two-sided α = 0.05 (separate confirmatory family; exploratory if J < 90 or the binary agreement criterion is missed). Sensitivity: logistic GLMM (adaptive quadrature) reporting the marginal risk difference; missing transfer answers imputed as 0; inverse-probability weighting on prior attainment. Coder misclassification is addressed in design (double coding when coder sensitivity or specificity at the threshold is below 0.90; codebook §6) and reported (agreement at the binary threshold). C − B on T is estimated with its 95% CI.

### 5.4 Secondary outcomes and multiplicity

Continuous and ordinal secondary outcomes: the primary model (or a cumulative-logit mixed model for ordinal codes); binary codes: logistic mixed model with marginal risk differences and cluster-bootstrap CIs. Secondary outcomes are reported with 95% CIs, unadjusted, and labelled as secondary.

### 5.5 Misdirection analysis (non-randomised, model-based)

There is no randomised market-based arm. The model projection of §8 is reported as a model projection only.

### 5.6 Missing data

Expected: Y below 5% (S3, S4); transfer answers 10–20% (planning range of §7.7). The primary analyses use observed outcomes (valid under missing at random given arm, stratum and unit); missingness is reported by arm; if it differs between arms by more than 5 percentage points, the multiple-imputation analysis becomes co-primary and inference requires agreement. A unit with no submissions is reported as lost and the remaining units are analysed.

---

## 6. Simulation-based design analysis (ADEMP)

Structure after Morris, White & Crowther (2019). Code: `code/model.py`, `code/calibrate.py`, `code/truth.py`, `code/sim.py`, `code/est.py`, `code/h3_sim.py`, `code/aggregate.py`. Results: `results/trial_results.csv`, `results/holm.csv`, `results/theta80.csv`, `results/h3_power.csv`, `results/numbers_trial.json`. This is an assumption-laden generative model, not a claim about students.

### 6.1 Data-generating mechanism (H1, H2)

- **Choice set.** All 127440 available, capacity-feasible designs for US-East users, **including** designs that breach the brief (latency > 150 ms; Single-AZ database). Western-Europe users are a robustness scenario.
- **Choice rule.** Multinomial logit (Gumbel-max): U = −3.0·z(log cost) − w_i·S_arm − 0.5·[spot] + H_SAZ·[Single-AZ] + H_LAT·[RTT > 150 ms] + η_j,region + Gumbel noise.
- **Brief-breach penalties.** H_SAZ = -5.512 and H_LAT = -2.270, calibrated so that in arm A at ICC 0.10 5% of submissions use a Single-AZ database and 3% breach the latency limit (arm-A compliance 92.2%). Weak-compliance sensitivity: 10% and 10% (H_SAZ = -4.788, H_LAT = -0.798).
- **Carbon weight.** w_i = clip(κ_i, 0, 5), κ_i = 1 + u_j + v_i, SD(v) = 0.6 (team: SD/√3). Maximum share of clipped weights in any cell: 0.000012.
- **Signal.** Arm A: region-blind folk proxy (log provisioned vCPU-hours, standby counted) × 0.5, plus λ_A × z(log regional grid factor) for the common-lecture region-awareness sensitivity (base λ_A = 0). Arm B: + θ × z(log location-based carbon). Arm C: + 0.8θ × z(log location-based carbon) and student SD × 0.75 (sensitivity: attenuation 0.6 and 1.0). Scenario M (not randomised): + θ × z(log market-based carbon).
- **Uptake θ.** θ ∈ {0 (null), 0.2822, 0.4662, 0.6433} (low, middle, high uptake of the displayed carbon), held fixed across ICCs and scenarios; effects are reported on the θ scale with the induced SD effect per ICC (§7.2).
- **Clustering.** η_j,r = 1.0·[r = latency-nearest region] + σ_r ξ_j,r; σ_u = 0.25σ_r. σ_r was calibrated so that the ICC of Y in arm A equals 0.05, 0.10, 0.20: σ_r = 1.236, 1.820, 2.774. The breach penalties and σ_r at ICC 0.10 were solved jointly by fixed-point iteration.
- **Unit sizes.** Gamma(mean 22.5, CV 0.3), rounded and clipped to [8, 45] (realised mean 22.46, CV 0.297). Tutor-merged units: two sections per unit, half of the section-level variance shared within the tutor. Team submissions: units at team sites contribute round(n/3) submissions (at least 2).
- **Sampling.** Exact two-stage sampling (group = region × AZ, then design within group by inverse CDF on a w grid of step 0.025), validated against exact Gumbel-max sampling over all designs at off-grid weights: max |z| for mean Y 1.47, smallest KS p 0.400, smallest group χ² p 0.191, maximum grid discretisation error in E[Y] 0.0013.

### 6.2 Estimands and true values

True arm means, variances and ICCs of every outcome were computed by 40-node Gauss–Hermite quadrature over v and common-random-number Monte Carlo over 40,000 clusters (`results/truth.json`).

### 6.3 Methods compared

REML random-intercept LMM with t on J − p df; cluster-means t; OLS with CR2 and Bell–McCaffrey df; naive OLS. Checks against independent implementations: LMM estimates within 0.0e+00 of statsmodels MixedLM; CR2 SE and BM df equal to a brute-force implementation within 0e+00 and 0e+00 (relative).

### 6.4 Simulation families and replications

| Family | Allocation | Varied | ICC | θ | J |
|---|---|---|---|---|---|
| MAIN | A:B:C | — | 0.05, 0.10, 0.20 | null, low, mid, high | 30, 45, 60, 90, 120 |
| EXTEND | A:B:C | — | 0.05, 0.10 | mid, high (null at J = 360, ICC 0.10) | 180, 240, 360 |
| FALLBACK | A:C | — | 0.05, 0.10, 0.20 | null, low, mid, high | 20, 30, 45, 60, 90, 120 |
| AWARE | A:B:C | λ_A = 0.15, 0.30 in all arms | 0.10 | low, mid, high | 45, 60, 90, 120 |
| ATTEN | A:B:C | C attenuation 0.6, 1.0 | 0.10 | low, mid, high | 45, 60, 90, 120 |
| TUTOR | A:B:C | sections merged in pairs | 0.10 | null, mid, high | 60, 90, 120 sections (30, 45, 60 units) |
| TEAM | A:B:C | share of team units 0.5, 1.0 | 0.10 | null, mid, high | 60, 90, 120 |
| WEAK | A:B:C | breach targets 10% / 10% | 0.10 | null, mid, high | 60, 90, 120 |
| WEU | A:B:C | Western-Europe users | 0.10 | null, low, mid, high | 60, 90, 120 |

Replications: 2,000 per null cell and 1,000 per non-null cell (290000 in total), seeds `SeedSequence([20261130, family, scenario, allocation, ICC, θ, J, variant, replication])`. EXTEND was added after the MAIN grid showed that 80% Holm power is not reached at J ≤ 120 for the middle uptake level. H3: §7.7.

---

## 7. Simulation results used for planning

All values: US-East users, LMM unless stated, Monte Carlo SE of a null-cell rejection rate ≈ 0.0049 and of a power estimate ≤ 0.016.

### 7.1 Validity

| Method | MAIN three-arm (B−A, C−A, C−B) | FALLBACK A:C | All families | Coverage, non-null MAIN and FALLBACK (B−A, C−A) |
|---|---|---|---|---|
| LMM (REML, t on J − p df) | 0.037–0.058 | 0.032–0.059 | 0.032–0.059 | 0.928–0.970 |
| OLS + CR2, Bell–McCaffrey df | 0.037–0.059 | 0.035–0.062 | 0.035–0.062 | 0.929–0.963 |
| Cluster-means t | 0.036–0.059 | 0.034–0.059 | 0.034–0.059 | 0.928–0.971 |
| Naive OLS | 0.172–0.429 | 0.178–0.419 | 0.131–0.429 | 0.563–0.835 |

- Naive OLS ignoring clustering: Type I error 0.17–0.19 at ICC 0.05, 0.27–0.30 at 0.10 and 0.40–0.43 at 0.20 (Figure 3b). It is not used for inference.
- Holm familywise error under the global null (MAIN): 0.039–0.057.
- Bias: largest |bias| of the LMM over non-null MAIN and FALLBACK cells 0.0089 log units (|bias|/MCSE ≤ 2.65). C − B coverage (LMM) 0.931–0.964.
- Mean estimated ICC of Y under the null at the planning ICC 0.10: 0.100.

### 7.2 Effect sizes on the uptake (θ) scale

θ is held fixed; the induced effect in SD units of arm-A Y therefore varies with the ICC (varying across ICC levels). True population differences (quadrature):

| ICC | θ | B − A: ΔY (log) | B − A: ΔY (%) | B − A: SD units | C − A: ΔY (log) | C − A: ΔY (%) | C − A: SD units | B − A: Δlog G (%) | B − A: Δlog C (%) | B − A: compliance (pp) |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.05 | 0.2822 | -0.058 | -5.6 | -0.105 | -0.047 | -4.6 | -0.085 | -7.8 | -0.21 | -0.21 |
| 0.05 | 0.4662 | -0.097 | -9.2 | -0.175 | -0.079 | -7.6 | -0.142 | -13.1 | -0.31 | -0.57 |
| 0.05 | 0.6433 | -0.134 | -12.5 | -0.242 | -0.109 | -10.3 | -0.197 | -18.1 | -0.42 | -1.08 |
| 0.10 | 0.2822 | -0.053 | -5.2 | -0.094 | -0.044 | -4.3 | -0.077 | -7.2 | -0.28 | -0.03 |
| 0.10 | 0.4662 | -0.087 | -8.3 | -0.154 | -0.071 | -6.9 | -0.126 | -11.9 | -0.44 | -0.32 |
| 0.10 | 0.6433 | -0.117 | -11.1 | -0.207 | -0.098 | -9.3 | -0.172 | -16.4 | -0.59 | -0.79 |
| 0.20 | 0.2822 | -0.048 | -4.6 | -0.080 | -0.039 | -3.9 | -0.066 | -6.5 | -0.38 | 0.30 |
| 0.20 | 0.4662 | -0.075 | -7.2 | -0.126 | -0.063 | -6.1 | -0.105 | -10.6 | -0.60 | 0.15 |
| 0.20 | 0.6433 | -0.098 | -9.4 | -0.165 | -0.084 | -8.0 | -0.140 | -14.5 | -0.81 | -0.24 |

- At the middle uptake level the B − A effect on Y is -0.175 to -0.126 SD across ICC 0.05–0.20.
- **Determinants of the standardised effect size.** (i) The worst-score rule adds a point mass at R_MAX: arm-A SD of Y is 0.566 (ICC 0.10). (ii) Because the ICC is calibrated on Y, which now carries within-unit breach noise, a planning ICC of 0.10 requires stronger unit-level region practice (σ_r = 1.820); the implied ICC of log carbon in arm A is 0.253. Strong unit-level region practice also limits how far a carbon display can move region choice. (iii) The choice set includes regions beyond the latency limit.
- Cost is essentially unchanged by carbon feedback (B − A: -0.44% in geometric-mean cost at ICC 0.10, middle uptake), and compliance changes by -0.32 percentage points (B − A) and -0.00 (C − A).

### 7.3 Three-arm Holm power for H1 and H2 (lead result; Figure 3a)

Middle uptake (θ = 0.4662); entries are Holm-adjusted power for H1 / H2 / both; rows J ≥ 180 are from the EXTEND family:

| J (units) | ICC 0.05: H1 / H2 / both | ICC 0.10: H1 / H2 / both | ICC 0.20: H1 / H2 / both |
|---|---|---|---|
| 30 | 0.13 / 0.09 / 0.06 | 0.10 / 0.07 / 0.04 | 0.04 / 0.05 / 0.02 |
| 45 | 0.21 / 0.15 / 0.10 | 0.13 / 0.09 / 0.05 | 0.06 / 0.06 / 0.02 |
| 60 | 0.28 / 0.20 / 0.12 | 0.15 / 0.11 / 0.06 | 0.08 / 0.06 / 0.03 |
| 90 | 0.42 / 0.31 / 0.24 | 0.23 / 0.18 / 0.11 | 0.12 / 0.09 / 0.05 |
| 120 | 0.53 / 0.39 / 0.31 | 0.29 / 0.23 / 0.15 | 0.14 / 0.10 / 0.06 |
| 180 | 0.76 / 0.61 / 0.57 | 0.49 / 0.33 / 0.27 | — |
| 240 | 0.88 / 0.76 / 0.73 | 0.62 / 0.47 / 0.41 | — |
| 360 | 0.98 / 0.90 / 0.89 | 0.81 / 0.67 / 0.63 | — |

High uptake (θ = 0.6433):

| J (units) | ICC 0.05: H1 / H2 / both | ICC 0.10: H1 / H2 / both | ICC 0.20: H1 / H2 / both |
|---|---|---|---|
| 30 | 0.25 / 0.18 / 0.13 | 0.14 / 0.11 / 0.06 | 0.07 / 0.06 / 0.03 |
| 45 | 0.36 / 0.27 / 0.20 | 0.21 / 0.16 / 0.10 | 0.12 / 0.08 / 0.05 |
| 60 | 0.53 / 0.39 / 0.32 | 0.25 / 0.19 / 0.13 | 0.11 / 0.09 / 0.05 |
| 90 | 0.70 / 0.55 / 0.49 | 0.44 / 0.33 / 0.25 | 0.20 / 0.14 / 0.10 |
| 120 | 0.83 / 0.70 / 0.66 | 0.56 / 0.42 / 0.34 | 0.23 / 0.18 / 0.12 |
| 180 | 0.97 / 0.88 / 0.87 | 0.72 / 0.60 / 0.54 | — |
| 240 | 0.99 / 0.95 / 0.95 | 0.85 / 0.73 / 0.69 | — |
| 360 | 1.00 / 1.00 / 1.00 | 0.96 / 0.89 / 0.88 | — |

Low uptake (θ = 0.2822):

| J (units) | ICC 0.05: H1 / H2 / both | ICC 0.10: H1 / H2 / both | ICC 0.20: H1 / H2 / both |
|---|---|---|---|
| 30 | 0.07 / 0.05 / 0.02 | 0.04 / 0.04 / 0.01 | 0.04 / 0.04 / 0.01 |
| 45 | 0.09 / 0.06 / 0.03 | 0.07 / 0.05 / 0.03 | 0.03 / 0.03 / 0.01 |
| 60 | 0.11 / 0.08 / 0.05 | 0.08 / 0.05 / 0.02 | 0.04 / 0.04 / 0.02 |
| 90 | 0.16 / 0.12 / 0.07 | 0.09 / 0.09 / 0.04 | 0.06 / 0.05 / 0.02 |
| 120 | 0.22 / 0.16 / 0.10 | 0.12 / 0.09 / 0.04 | 0.06 / 0.05 / 0.02 |

**Where 80% is reached.**

- Within the planning grid (J ≤ 120), 80% Holm power is reached only for H1 at high uptake and ICC 0.05 (J = 120: 0.83). It is not reached for H2, for both hypotheses, or at ICC ≥ 0.10 for any uptake level.
- At J = 60 (ICC 0.10, middle uptake), Holm power is 0.15 for H1, 0.11 for H2 and 0.06 for both. At J = 120: 0.29, 0.23 and 0.15.
- Middle uptake, 80% for H1 needs about J = 360 at ICC 0.10 (power 0.81; H2 0.67) and between 180 and 240 at ICC 0.05 (0.76 and 0.88); for H2 at ICC 0.05, between 240 and 360 (0.76 and 0.90). High uptake, ICC 0.10: H1 0.85 at J = 240.
- Uptake needed for 80% Holm power (θ80, probit interpolation; "> 0.6433" = beyond the simulated range):

| J | ICC 0.05: H1 / H2 | ICC 0.10: H1 / H2 | ICC 0.20: H1 / H2 | ICC 0.10: fallback C − A |
|---|---|---|---|---|
| 20 | — | — | — | > 0.6433 |
| 30 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 |
| 45 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 |
| 60 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 |
| 90 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 |
| 120 | 0.62 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 / > 0.6433 | > 0.6433 |

- **Precision at the planning ICC 0.10.** Expected 95% CI half-width for B − A on Y: ±0.135 log units (±14.4%) at J = 60, ±0.110 at J = 90 and ±0.094 (±9.9%) at J = 120, against a true middle-uptake difference of -0.087. C − B is estimated with the same precision; its true difference is +0.0155, far below what any feasible trial can detect.

### 7.4 The A-vs-C contingency, simulated directly

Two arms A:C (1:1), C-arm response as declared (attenuation 0.8, SD × 0.75); power of the two-sided LMM test of C − A at α = 0.05 (H2 as sole primary):

| J (units) | ICC 0.05: θ low / mid / high | ICC 0.10: θ low / mid / high | ICC 0.20: θ low / mid / high | Type I (ICC 0.05–0.20) |
|---|---|---|---|---|
| 20 | 0.08 / 0.14 / 0.22 | 0.07 / 0.10 / 0.15 | 0.04 / 0.06 / 0.09 | 0.046–0.055 |
| 30 | 0.10 / 0.21 / 0.35 | 0.06 / 0.13 / 0.20 | 0.04 / 0.08 / 0.09 | 0.032–0.054 |
| 45 | 0.12 / 0.31 / 0.50 | 0.10 / 0.17 / 0.29 | 0.06 / 0.10 / 0.15 | 0.046–0.051 |
| 60 | 0.18 / 0.37 / 0.60 | 0.11 / 0.22 / 0.38 | 0.08 / 0.12 / 0.19 | 0.046–0.059 |
| 90 | 0.23 / 0.50 / 0.81 | 0.15 / 0.31 / 0.52 | 0.08 / 0.17 / 0.28 | 0.037–0.054 |
| 120 | 0.29 / 0.66 / 0.90 | 0.17 / 0.44 / 0.64 | 0.11 / 0.20 / 0.35 | 0.042–0.051 |

At equal J, the two-arm design roughly doubles the power for C − A relative to H2 in the three-arm design (ICC 0.10, middle uptake, J = 60: 0.22 vs 0.11; J = 90: 0.31 vs 0.18), because each arm has half rather than a third of the units and no Holm adjustment is needed. A-vs-C power is lower than an A-vs-B contrast at equal J because C's modelled attenuation is 0.8.

### 7.5–7.6 Sensitivity analyses, including units

ICC 0.10, middle uptake; Holm power H1 / H2 / both:

| Scenario (ICC 0.10, θ mid) | J = 60: H1 / H2 / both | J = 90 | J = 120 | null FWER (J = 60–120) |
|---|---|---|---|---|
| Base (MAIN) | 0.15 / 0.11 / 0.06 | 0.23 / 0.18 / 0.11 | 0.29 / 0.23 / 0.15 | 0.045–0.054 |
| Region awareness λ_A = 0.15 (all arms) | 0.15 / 0.10 / 0.06 | 0.26 / 0.18 / 0.12 | 0.32 / 0.22 / 0.16 | — |
| Region awareness λ_A = 0.30 (all arms) | 0.15 / 0.12 / 0.07 | 0.20 / 0.16 / 0.10 | 0.30 / 0.23 / 0.17 | — |
| Arm-C attenuation 0.6 | 0.16 / 0.07 / 0.05 | 0.23 / 0.11 / 0.08 | 0.31 / 0.14 / 0.10 | — |
| Arm-C attenuation 1.0 | 0.16 / 0.16 / 0.08 | 0.23 / 0.24 / 0.15 | 0.33 / 0.33 / 0.21 | — |
| Tutor-merged (column J = sections; units = J/2) | 0.12 / 0.09 / 0.05 | 0.18 / 0.14 / 0.08 | 0.24 / 0.18 / 0.12 | 0.039–0.043 |
| Team submissions at 50% of units | 0.14 / 0.11 / 0.06 | 0.18 / 0.13 / 0.08 | 0.27 / 0.20 / 0.14 | 0.049–0.051 |
| Team submissions at all units | 0.11 / 0.08 / 0.04 | 0.17 / 0.13 / 0.08 | 0.20 / 0.16 / 0.10 | 0.045–0.053 |
| Weak brief compliance (10% / 10%) | 0.14 / 0.12 / 0.06 | 0.19 / 0.16 / 0.10 | 0.28 / 0.22 / 0.17 | 0.040–0.046 |
| Western-Europe users | 0.18 / 0.16 / 0.10 | 0.29 / 0.21 / 0.16 | 0.36 / 0.27 / 0.21 | 0.045–0.052 |

- **Common-lecture region awareness** (all arms act on λ_A × the regional grid signal): arm-A cleaner-region share rises from 0.299 to 0.344 (λ_A = 0.15) and 0.394 (0.30), but the B − A difference in Y is essentially unchanged (-0.0870 vs -0.0915 and -0.0923), because the lecture term enters every arm additively. A model in which the display *replaces* rather than adds to lecture knowledge would shrink the contrast; it was not simulated.
- **Arm-C attenuation** 0.6 / 0.8 / 1.0 gives C − A differences of -0.0540 / -0.0715 / -0.0887 in Y; H2 power moves accordingly, while H1 is unaffected.
- **Tutor-merged units.** With two sections per tutor, J sections give J/2 randomisation units of about twice the size; power lies between that of the same number of unmerged units and that of independently randomised sections (120 sections = 60 tutors: H1 0.24, versus 0.15 for 60 unmerged units and 0.29 if the 120 sections could be randomised independently). Null familywise error stays nominal (table). **J in this protocol always counts tutors.**
- **Team submissions.** When all units submit team projects (team size 3), each unit contributes about a third as many observations for Y (mean total 898 vs 2,700 submissions per trial at J = 120); H1 power falls from 0.29 to 0.20. H3 is unaffected because the transfer task is individual.
- **Weak brief compliance** (10% Single-AZ and 10% latency breaches in arm A): power is similar to the base case because breaches are frequent in every arm; the worst-score rule then mainly adds noise.
- **Western-Europe users:** slightly higher power (H1 0.36 at J = 120).

### 7.7 H3: transfer-task power

DGM and analysis in `code/h3_sim.py` (beta-binomial unit prevalences; MCAR missing transfer answers; coder misclassification at the binary threshold; LMM on the observed 0/1 code, three arms, t on J − 3 df). Grid: baseline prevalence 0.15, 0.25, 0.35, 0.50; latent differences +8, +12, +16, +20 pp (B gains half of C's difference); ICC 0.02, 0.05, 0.10, 0.15; sensitivity/specificity (0.85, 0.85), (0.90, 0.90), (0.95, 0.95), (0.85, 0.95), (0.95, 0.85); missing 10% or 20%; J 30–120; 1,000 replications per non-null cell and 2,000 per null cell. Two-sided Type I error over null cells 0.039–0.065; CI coverage 0.914–0.974.

Planning scenario (baseline 0.25, ICC 0.05, sensitivity = specificity = 0.9, so the observed difference is 0.80 × the latent one; 20% missing), power of C − A at α = 0.05:

| True difference (latent) | J = 30 | J = 45 | J = 60 | J = 90 | J = 120 |
|---|---|---|---|---|---|
| null (Type I, two-sided) | 0.061 | 0.050 | 0.047 | 0.046 | 0.042 |
| +8 pp | 0.172 | 0.257 | 0.302 | 0.424 | 0.536 |
| +12 pp | 0.304 | 0.459 | 0.607 | 0.711 | 0.883 |
| +16 pp | 0.502 | 0.667 | 0.808 | 0.924 | 0.981 |
| +20 pp | 0.659 | 0.858 | 0.944 | 0.988 | 0.999 |

C − B in the same scenario (key secondary, not tested):

| True difference (latent) | J = 30 | J = 45 | J = 60 | J = 90 | J = 120 |
|---|---|---|---|---|---|
| null (Type I, two-sided) | 0.053 | 0.046 | 0.051 | 0.060 | 0.047 |
| +8 pp | 0.079 | 0.073 | 0.109 | 0.147 | 0.173 |
| +12 pp | 0.115 | 0.165 | 0.204 | 0.273 | 0.356 |
| +16 pp | 0.170 | 0.247 | 0.286 | 0.414 | 0.483 |
| +20 pp | 0.227 | 0.349 | 0.422 | 0.567 | 0.692 |

Whole grid (C − A, α = 0.05):

| J | Difference | Power: min | median | max | Share of the 160 grid cells with power ≥ 0.80 |
|---|---|---|---|---|---|
| 30 | +8 pp | 0.09 | 0.15 | 0.31 | 0.00 |
| 30 | +12 pp | 0.14 | 0.29 | 0.57 | 0.00 |
| 30 | +16 pp | 0.27 | 0.46 | 0.80 | 0.01 |
| 30 | +20 pp | 0.40 | 0.65 | 0.93 | 0.14 |
| 45 | +8 pp | 0.12 | 0.22 | 0.45 | 0.00 |
| 45 | +12 pp | 0.24 | 0.41 | 0.75 | 0.00 |
| 45 | +16 pp | 0.40 | 0.63 | 0.94 | 0.12 |
| 45 | +20 pp | 0.57 | 0.81 | 0.99 | 0.52 |
| 60 | +8 pp | 0.15 | 0.27 | 0.55 | 0.00 |
| 60 | +12 pp | 0.32 | 0.52 | 0.85 | 0.02 |
| 60 | +16 pp | 0.51 | 0.77 | 0.98 | 0.40 |
| 60 | +20 pp | 0.69 | 0.91 | 1.00 | 0.81 |
| 90 | +8 pp | 0.21 | 0.39 | 0.76 | 0.00 |
| 90 | +12 pp | 0.44 | 0.70 | 0.96 | 0.26 |
| 90 | +16 pp | 0.69 | 0.91 | 1.00 | 0.79 |
| 90 | +20 pp | 0.84 | 0.98 | 1.00 | 1.00 |
| 120 | +8 pp | 0.28 | 0.49 | 0.88 | 0.02 |
| 120 | +12 pp | 0.54 | 0.83 | 0.99 | 0.56 |
| 120 | +16 pp | 0.80 | 0.97 | 1.00 | 0.99 |
| 120 | +20 pp | 0.93 | 1.00 | 1.00 | 1.00 |

Two-arm A:C contingency (sensitivity = specificity = 0.90, 10% missing, baseline 0.25, ICC 0.05):

| True difference (latent) | J = 20 | J = 30 | J = 45 | J = 60 | J = 90 | J = 120 |
|---|---|---|---|---|---|---|
| null (Type I, two-sided) | 0.052 | 0.050 | 0.052 | 0.059 | 0.053 | 0.042 |
| +8 pp | 0.184 | 0.250 | 0.365 | 0.430 | 0.596 | 0.737 |
| +12 pp | 0.330 | 0.452 | 0.647 | 0.777 | 0.913 | 0.973 |
| +16 pp | 0.512 | 0.710 | 0.864 | 0.946 | 0.994 | 0.998 |
| +20 pp | 0.722 | 0.882 | 0.965 | 0.997 | 1.000 | 1.000 |

**Recommendation for H3.** Under the planning scenario, 80% power for C − A is reached at J = 120 for a +12 pp latent difference (0.88; J = 90: 0.71; J = 60: 0.61), and at J = 60 for +16 pp (0.81). Across the whole grid at J = 120, 56% of the +12 pp cells and 99% of the +16 pp cells reach 80%; a +8 pp difference is not detectable (median power at J = 120 below 0.5). C − B on the transfer task is not detectable at any J ≤ 120 (power ≤ 0.69 even for a +20 pp C − A difference). H3 is therefore recommended as a **confirmatory hypothesis in a separate secondary family** (C vs A, α = 0.05) with **J = 120 units**, not as a co-primary hypothesis: its baseline prevalence and effect size have no empirical anchor (no pilot exists), and the H3 test is conditional on coder agreement at the binary threshold. At 90 ≤ J < 120 it stays confirmatory with the lower power stated; below J = 90 it is exploratory. In the A:C contingency, H3 keeps the same contrast; at J = 60 its power is 0.78 for +12 pp (10% missing).

### 7.8 Co-outcomes (ICC 0.10, middle uptake, MAIN; directional power for Y, purchase-normalised Y and log carbon on B − A and C − A; two-sided rejection rate otherwise)

| Outcome | Contrast | True difference | Power J = 60 | J = 90 | J = 120 |
|---|---|---|---|---|---|
| Service-matched regret Y | B-A | -0.0870 (-8.3%) | 0.22 | 0.31 | 0.37 |
| Service-matched regret Y | C-A | -0.0715 (-6.9%) | 0.15 | 0.22 | 0.28 |
| Service-matched regret Y | C-B | 0.0155 (1.6%) | 0.05 | 0.07 | 0.08 |
| Log carbon | B-A | -0.1266 (-11.9%) | 0.36 | 0.48 | 0.59 |
| Log carbon | C-A | -0.0979 (-9.3%) | 0.21 | 0.31 | 0.39 |
| Log carbon | C-B | 0.0287 (2.9%) | 0.07 | 0.09 | 0.10 |
| Log cost | B-A | -0.0044 (-0.4%) | 0.06 | 0.08 | 0.09 |
| Log cost | C-A | -0.0038 (-0.4%) | 0.05 | 0.07 | 0.08 |
| Log cost | C-B | 0.0006 (0.1%) | 0.04 | 0.05 | 0.05 |
| Brief compliance | B-A | -0.32 pp | 0.06 | 0.06 | 0.06 |
| Brief compliance | C-A | -0.00 pp | 0.05 | 0.05 | 0.04 |
| Brief compliance | C-B | 0.31 pp | 0.05 | 0.05 | 0.04 |
| Purchase-normalised regret | B-A | -0.0859 (-8.2%) | 0.21 | 0.31 | 0.37 |
| Purchase-normalised regret | C-A | -0.0707 (-6.8%) | 0.15 | 0.22 | 0.27 |
| Purchase-normalised regret | C-B | 0.0151 (1.5%) | 0.05 | 0.07 | 0.08 |
| Cleaner region | B-A | 11.21 pp | 0.24 | 0.31 | 0.41 |
| Cleaner region | C-A | 8.66 pp | 0.16 | 0.21 | 0.25 |
| Cleaner region | C-B | -2.55 pp | 0.06 | 0.07 | 0.08 |

Log carbon has higher power than Y, partly because it is not diluted by the breach rule; compliance changes too little for any feasible trial to detect a difference in the model.

### 7.9 Sample-size decision

1. **Planned J = 120 units (40 per arm)**, counting tutors; with two sections per tutor this is about 240 sections.
2. **H1/H2 remain the confirmatory primary family**, but the design analysis shows that under the declared model they are powered (≥ 80%) only for high uptake at ICC ≈ 0.05; for the middle uptake level, 80% Holm power for H1 would need about 200–360 units depending on the ICC, exceeding single-institution recruitment capacity. The protocol therefore states the H1/H2 limitation in advance: non-rejections are reported with CIs and compared with the detectable effects of §7.3, never as evidence of no effect.
3. **H3 sets the sample size** (§7.7).
4. **Design levers that were not simulated but would raise power** are recorded for the registration decision: a common tool template and demonstration region across tutors (reduces unit-level region practice, the source of the ICC in the model), stratification by tutors' habitual demonstration region, and log carbon as the primary variable with compliance as a co-primary guardrail (log carbon had higher power than Y in §7.8). Any such change will be made before registration and recorded in the deviations log.
5. **A pilot** in one offering (not a source of efficacy estimates) is recommended before registration to estimate the ICC, breach rates and transfer-task baseline prevalence that drive these numbers.

---

## 8. Misdirection projection (model-based, not a trial result)

The model ran the same uptake levels with a market-based display (provider's all-regions-matched figures, i.e. embodied emissions only). "Retained benefit" is a **ratio of log-carbon changes**: Δlog G(M − A) / Δlog G(B − A), where Δlog G is the difference in mean log location-based carbon. On the percent scale the corresponding ratio is (e^{Δ_M} − 1)/(e^{Δ_B} − 1).

| θ | ICC | B − A: Δlog G (percent) | M − A: Δlog G (percent) | Retained, log ratio | Retained, percent ratio | M − A: compliance (pp) | M − A: Y |
|---|---|---|---|---|---|---|---|
| 0.2822 | 0.05 | -0.0809 (-7.8%) | -0.0210 (-2.1%) | 0.260 | 0.267 | -1.31 | +0.0013 |
| 0.4662 | 0.05 | -0.1401 (-13.1%) | -0.0337 (-3.3%) | 0.241 | 0.253 | -2.42 | +0.0079 |
| 0.6433 | 0.05 | -0.2002 (-18.1%) | -0.0457 (-4.5%) | 0.228 | 0.246 | -3.71 | +0.0186 |
| 0.2822 | 0.10 | -0.0743 (-7.2%) | -0.0213 (-2.1%) | 0.287 | 0.294 | -1.37 | +0.0025 |
| 0.4662 | 0.10 | -0.1266 (-11.9%) | -0.0344 (-3.4%) | 0.272 | 0.284 | -2.55 | +0.0103 |
| 0.6433 | 0.10 | -0.1788 (-16.4%) | -0.0466 (-4.5%) | 0.261 | 0.278 | -3.93 | +0.0224 |
| 0.2822 | 0.20 | -0.0667 (-6.5%) | -0.0218 (-2.2%) | 0.327 | 0.334 | -1.51 | +0.0053 |
| 0.4662 | 0.20 | -0.1120 (-10.6%) | -0.0354 (-3.5%) | 0.316 | 0.328 | -2.83 | +0.0157 |
| 0.6433 | 0.20 | -0.1564 (-14.5%) | -0.0482 (-4.7%) | 0.308 | 0.325 | -4.40 | +0.0309 |
| 0.2822 (WEU) | 0.10 | -0.1073 (-10.2%) | -0.0233 (-2.3%) | 0.217 | 0.226 | -1.41 | +0.0091 |
| 0.4662 (WEU) | 0.10 | -0.1724 (-15.8%) | -0.0374 (-3.7%) | 0.217 | 0.232 | -2.61 | +0.0226 |
| 0.6433 (WEU) | 0.10 | -0.2307 (-20.6%) | -0.0504 (-4.9%) | 0.218 | 0.239 | -4.00 | +0.0416 |

Interpretation: a market-based display removes the region lever from the signal while displayed numbers still fall, so students can reduce displayed carbon mainly by provisioning less or by moving to a Single-AZ database (which halves embodied database emissions but breaches the brief). Under the service-matched endpoint, the breach rule therefore makes the market-based display *worse* than cost-only feedback on Y in the model. This is a consequence of the declared choice model and the all-matched display, not an empirical finding; the trial does not randomise a market-based arm (§10).

---

## 9. Threats to validity and mitigations

| Threat | Mitigation / measurement |
|---|---|
| Contamination between arms | Tool access gated by unit login; tutor-level randomisation units; post-survey item on carbon information from other sources; reported descriptively |
| Tutor effects | Arm-specific scripts; tutor checklist; unit random effects; stratification by time slot |
| Goodhart: optimising the displayed metric at the expense of the brief (Single-AZ, regions beyond the latency limit) | Breach rule S2 (a breach can never score better than a compliant design); compliance co-outcome by arm; WEAK sensitivity family |
| Endpoint is close to log carbon | Reported explicitly (§4.2); co-outcome log G; compliant-only and raw-breach sensitivity analyses (§5.2) |
| Misdirection by accounting basis | No market-based arm; model projection (§8); C-ACC and MB-ZERO codes; transfer task Q4 |
| Model dependence of Y | Frozen snapshot registered with the protocol; Y recomputed under alternative accounting methods (exploratory); effects described as effects on modelled carbon |
| Few, large clusters | t on between-within df; CR2 sensitivity; tutor-level units counted in J |
| Coder masking and misclassification | Transfer answers written without arm tools; agreement at the binary H3 threshold; double coding when coder sensitivity or specificity is below 0.90 |
| Construct of H3 | Common unassisted transfer task; H3 requires carbon to be integrated in a trade-off (SOLO ≥ 3 alone is insufficient); justified higher-carbon choices can score 1 |
| Generalisability | One provider (AWS), one workload family; US-East, Western-Europe and Australian user scenarios reported for the endpoint rules |

## 10. Ethics

Minimal-risk educational research embedded in normal teaching; all arms receive at least current practice; the rubric is arm-neutral and carbon is not graded; transfer task for completion credit only; opt-out consent collected by someone other than the grader; no arm shows false information and the market-based scenario is not shown to students; approval by each participating institution's research ethics board is required before registration; researchers who teach the course do not see identifiable research data before grades are final.

## 11. Data management

Study IDs replace student IDs (key held by the data manager). Data: decision tables, rationales and transfer answers (de-identified text), tool logs, survey responses, unit and stratum identifiers, banded prior attainment. Institutional encrypted storage; retention 5 years after publication. De-identified decision-level data, codes and tool-log summaries will be shared under CC BY 4.0 after a disclosure check; free text only under a data-use agreement. The frozen snapshot, design-space model, simulation code and analysis code are deposited with the registration.

## 12. Deviations policy

The protocol, the justification codebook (`codebook.md`), transfer task, analysis code (run on simulated data from `code/sim.py`) and the randomisation seed are frozen and time-stamped at registration, before randomisation. Every deviation is reported with date, reason and whether it preceded unblinding. If the primary LMM is singular, σ_u² is fixed at 0, the between-within df are kept and the CR2 analysis is reported alongside. If the logistic GLMM fails, GEE with exchangeable working correlation and the Mancl–DeRouen correction is used.

## 13. Timeline and registration fields

| Milestone | Timing |
|---|---|
| Ethics approval; tool frozen; **registration** | Before the course offering |
| Enrolment deadline; tutor assignments fixed; randomisation | Week 2 |
| Final design stage (intervention) | Final 3–4 weeks |
| Transfer task (all arms, individually) | After final submission, before debrief |
| Masked coding and reliability rounds | After grades are released |
| Unblinding of arm labels to the analyst | After coding is complete and the primary analysis code has run on masked labels |

**Fields to complete at registration (none exists yet):** registry and registration number; registration date; registered seed; participating campuses, strata and expected units; ethics approvals; tool version hash; snapshot hash (`data/provenance.csv` of the model archive); final J and the decision on the contingency.

## 14. Declared assumptions of the planning simulation

1. Students choose by multinomial logit over all available designs with cost weight 3.0 per SD of log cost; heterogeneity only in the carbon weight and in unit region preference.
2. Brief breaches are discouraged by constant group penalties calibrated to 5% Single-AZ and 3% latency breaches in arm A (10% and 10% in the sensitivity family).
3. Arm A acts on a region-blind folk proxy (weight 0.5) unless the common lecture is assumed to give region awareness (λ_A).
4. Carbon concern has the same distribution in every arm.
5. Arm C attenuates the carbon weight to 0.8θ and reduces the student SD by 25% (0.6 and 1.0 tested).
6. Unit sizes follow Gamma(22.5, CV 0.3) clipped to [8, 45] and are independent of outcomes; stratification is ignored (slightly conservative).
7. Missing Y and attrition are not simulated for H1/H2 (expected below 5%); transfer-task missingness is simulated for H3 (10–20%, missing completely at random).
8. θ levels are illustrative uptake levels; no prior trial of design-time carbon feedback for students anchors them.
9. H3: arm-level prevalences, beta-distributed unit prevalences with the stated ICC, and coder misclassification independent of arm.

## References

Bell, R.M. and McCaffrey, D.F. (2002) 'Bias reduction in standard errors for linear regression with multi-stage samples', *Survey Methodology*, 28(2), pp. 169–181.

Biggs, J.B. and Collis, K.F. (1982) *Evaluating the Quality of Learning: The SOLO Taxonomy*. New York: Academic Press.

Krippendorff, K. (2019) *Content Analysis: An Introduction to Its Methodology*. 4th edn. Thousand Oaks, CA: SAGE.

Morris, T.P., White, I.R. and Crowther, M.J. (2019) 'Using simulation studies to evaluate statistical methods', *Statistics in Medicine*, 38(11), pp. 2074–2102.

Pustejovsky, J.E. and Tipton, E. (2018) 'Small-sample methods for cluster-robust variance estimation and hypothesis testing in fixed effects models', *Journal of Business & Economic Statistics*, 36(4), pp. 672–683.
