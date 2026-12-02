# Tool-Audit Codebook: Cost and Carbon Feedback for a Three-Tier AWS Design Assignment

Companion files: `tool_audit.csv`, `decision_matrix.csv`, `c8_by_coder.csv`, `adjudication_log.csv`, `candidate_log.csv`, `irr_summary.json`, `boavizta_benchmark.md`, `human_ratings_template.csv`.

## 1. Unit of Analysis and Scope

The unit is a **tool-mode x criterion** cell. A tool-mode is one way of using a tool that changes what the criteria measure (for example Cloud Scanner simulating an inventory file versus scanning a live account). C1, C3, C6, C7 and C8 are coded within the same mode; a capability of one mode is never credited to another.

The assignment is the seven-decision redesign of the three-tier AWS application in Study 1 (ALB + EC2 Auto Scaling group, RDS PostgreSQL, S3, optional CloudFront). Decision levels are those of the design model (`decision_matrix.csv`, column `levels`).

Roles: `aws_task` (19 tool-modes of 16 tools, counted); `cross_provider` (Google Cloud Carbon Footprint and Azure Carbon optimization: illustrations of provider reporting on other clouds, coded on C1-C7, C8 = NA, not counted); `reference_standard` (SCI, ISO/IEC 21031:2024: a standard, not a tool, not rated); `context` (AWS Academy Learner Lab, C7 only).

## 2. Sample: Inclusion Rules

- **R1** Estimates a cost (USD) or carbon (CO2e) quantity for specified or deployed cloud resources. Excludes grid-intensity-only services, coefficient datasets, methodologies and energy-only process meters.
- **R2** Applicable to the AWS three-tier assignment: accepts AWS resources (at least EC2) as input, or observes them in an AWS account.
- **R3** Usable by students or instructors: open source, a free web tool, a free tier, or a feature of a standard AWS account; commercial-licence-only platforms excluded.
- **R4** Auditable and current: documentation retrievable and archivable for coding; not archived or deprecated; release or repository activity within the preceding 24 months.

A candidate enters the AWS-task sample if it meets R1-R4. Candidates that meet R1-R3 but whose documentation could not be retrieved are logged as `eligible_not_audited` (Greenpixie, Holori, Brainboard, HCP Terraform cost estimation) and are an acknowledged gap. Every candidate, decision and reason is recorded in `candidate_log.csv`.

## 3. Codes

| Code | Meaning |
|---|---|
| 2 | Criterion met as documented or observed. |
| 1 | Partly met, or met only with a workaround, registration, permission grant or restriction. |
| 0 | Not met: the evidence shows the tool-mode lacks the property. |
| NA | Not applicable: the criterion cannot apply to this tool-mode by its nature (C4 for a cost-only tool; C6 for a mode with no observed data stream). NA is a statement about applicability, not a judgement. |
| U | Unknown/unverifiable: the criterion applies, but the decisive fact is not publicly documented or could not be observed. U is never used for "not met". |

## 4. Criteria and Anchors

**C1 Latency from design change to signal.** Time from a student changing a design (or a deployed configuration) to the tool showing the consequence, within the same tool-mode. 2 = within 1 hour (same working session). 1 = more than 1 hour and up to 7 days (before the next weekly session of a course stage). 0 = more than 7 days. The thresholds are contiguous. Record the basis: `documented_schedule` (a provider publication cutoff, e.g. "by the 21st"), `documented_design` (the documentation describes an interactive or per-run result), `inferred_design`, or `observed_handson` (measured). For monthly reports, latency is computed from the scheduled cutoff and the day of the change.

**C2 Granularity.** Finest unit to which the signal is attributed. 2 = per resource or per configured design element (instance, DB instance, IaC resource, calculator line, manifest node). 1 = per service x region x account (or project), or one computation per form. 0 = account- or workload-level only.

**C3 Pre-deployment counterfactual capability (this mode).** 2 = this mode estimates an arbitrary undeployed design from a specification, with no deployed resources. 1 = limited what-ifs on deployed resources (rightsizing, idle shutdown), a qualitative design review, or an arbitrary design only through a manual workaround. 0 = this mode reports observed usage only.

**C4 Accounting basis and scopes (carbon).** 2 = basis explicitly disclosed, location-based figures available, embodied (Scope 3 hardware) emissions included. 1 = basis disclosed but location-based figures missing/undocumented, or embodied emissions or a material boundary element (e.g. PUE) omitted, or the basis depends on user choices. 0 = no carbon accounting, or basis undisclosed. NA = cost-only tool-mode.

**C5 Transparency of method and uncertainty.** 2 = method fully documented or open AND either quantitative uncertainty (ranges) reported or the signal is a metered billing record. 1 = method documented or open but point estimates without ranges, or reliant on user-supplied usage assumptions, or method only summarised. 0 = opaque.

**C6 Data lag and resolution of observed data (this mode).** Concerns a stream the mode observes after deployment. 2 = lag of at most 1 hour and sub-daily resolution. 1 = lag of more than 1 hour and up to 7 days, or daily resolution. 0 = lag of more than 7 days or monthly resolution only. NA = the mode observes no data (design-time estimator or simulation). Thresholds match C1. Record whether the lag is a documented schedule or observed.

**C7 Access requirements.** 2 = student self-serve: usable by an individual student at no cost with no registration and no cloud account (public web tool or local open-source install). 1 = needs one of: a free third-party account or API key; the student's own cloud account with ordinary IAM permissions; or instructor provisioning documented as possible (IAM/billing-role grant, organisation opt-in). 0 = needs payer/management or billing privileges that cannot be delegated to a learner account, or a paid licence only. U = the decisive requirement is undocumented. Learner Lab (sandbox) entitlement is recorded separately as `available` / `unavailable` / `unknown` / `not needed`.

**C8 Coverage of the seven assignment decisions (derived).** Computed from the decision-coverage matrix for the tool-mode's primary signal. Each decision is coded E (explicit: every level is an input, or the deployed level is attributable), A (approximated: proxy input, at least half the levels, manual workaround, or aggregate-only attribution), Z (valid zero by construction: the signal correctly does not depend on the decision, e.g. carbon vs purchase option), N (not representable: fewer than half the levels and no proxy), U (unknown). Score S = count(E,Z) + 0.5 x count(A). C8 = 2 if S >= 6; 1 if 3 <= S < 6; 0 if S < 3; U if the U cells could move the code across a threshold. NA for cross-provider illustrations, which cannot represent an AWS assignment.

## 5. Decision-Coverage Matrix

| Code | Meaning |
|---|---|
| E | Represented explicitly: every level of the decision is an input that changes the signal, or (post-deployment) the deployed level is attributable in the signal. |
| A | Approximated: a proxy input, at least half of the levels, a manual workaround, or aggregate-only attribution. |
| Z | Valid zero by construction: the signal correctly does not depend on this decision (e.g. carbon does not depend on payment terms). |
| N | Not representable: fewer than half of the levels and no proxy, or the component is outside the tool scope. |
| U | Unknown: documentation does not settle the question. |

For dual-signal tools (GreenOps, Finitizer) the primary signal is carbon; the cost signal is coded as a secondary row and reported, while C8 uses the primary signal. `c8_by_coder.csv` also reports C8 under a sensitivity rule in which every Z is read as N.

## 6. Evidence Rules and Denominators

1. Sources: official provider documentation, open-source repository documentation and source files, public service-definition files (AWS Pricing Calculator data host), and outputs of hands-on benchmark runs (`boavizta_benchmark.json`).
2. Every evidence item is a verbatim quotation from its source document or benchmark output.
3. Denominators (`tool_audit.csv`): 177 rows = 152 AWS-task rows (19 tool-modes x 8 criteria) + 16 cross-provider rows + 8 SCI rows (reference standard, not rated) + 1 Learner Lab context row. The 148 directly rated cells (C1-C7 of 21 tool-modes plus the Learner Lab C7 cell) cite 176 verbatim quotation items; the 21 C8 rows are derived from the decision-coverage matrix (19) or NA (2). The decision-coverage matrix (`decision_matrix.csv`) has 147 cells (21 tool-mode signals x 7 decisions).
4. Independent double-coding, adjudication rationales (`adjudication_log.csv`), and agreement statistics (`scripts/summarize_audit.py` -> `irr_summary.json`) are accompanied by `human_ratings_template.csv` (295 blank cells) for independent human re-coding.
