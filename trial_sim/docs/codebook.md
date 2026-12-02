# Justification Codebook: Structure and Carbon-Specific Reasoning in Cloud-Architecture Rationales

Preregistration-ready draft (not yet registered). Companion to `protocol.md`. The codebook will be frozen and time-stamped with the protocol before any student text is coded. No student data exist; every example below is **constructed** for coder training, with figures read from the frozen cost and carbon model (`results/anchor_numbers.csv`, `results/transfer_numbers.json`).

## 1. What is coded, and why the codes are separated

Two texts are coded for every student:

| Text | Condition | Used for |
|---|---|---|
| **R** = design rationale of the assessed task (≤ 800 words + decision table) | *Assisted*: written with the arm's feedback tool | Secondary outcomes (reasoning under assistance) |
| **T** = answers to the common transfer task (`transfer_task.md`, Q1–Q5) | *Unassisted*: same information sheet and no tool in every arm | **H3** and transfer secondary outcomes |

Codes are kept in two families so that a fluent structure cannot stand in for carbon literacy, and vice versa:

1. **Structure** — one holistic SOLO level (0–4) per text (§3). SOLO describes *how criteria are related*, whatever the criteria are.
2. **Carbon-specific dimensions** — scored separately (§4): carbon integration (C-INT), estimate accuracy against the frozen model (C-EST), accounting-basis interpretation (C-ACC), uncertainty use (C-UNC) and a quantified trade-off involving carbon (C-TRD). Two non-carbon codes are kept: OPT (other-pillar trade-off) and QNT (any quantified trade-off).

**What is not coded:** whether the student chose a low-carbon design. That is measured by the primary outcome Y and the co-outcomes, computed from the decision table (protocol §4.2–4.3). A justified higher-carbon choice can receive the highest codes.

## 2. Vocabulary of the model (for coders)

| Term | Meaning in this assessment |
|---|---|
| Cost | Annual list-price cost (USD) from the frozen price snapshot: EC2, ALB, RDS, S3, egress, CloudFront |
| Carbon (Estimate 1) | Annual kgCO2e = operational (electricity × average grid factor of the region, location-based, CCF coefficients) + embodied (server manufacture allocated by vCPU share). This is the figure arms B and C see |
| Market-based | Operational emissions net of renewable-energy purchases. Under the provider's all-regions-matched claim, operational emissions are zero in every region and only the embodied part remains |
| Brief | RTT ≤ 150 ms from the users and a **Multi-AZ** database (US-East users in the assessed task) |
| **Model boundary** | The estimator counts EC2 and RDS server energy and manufacture, and RDS storage energy. It does **not** count load balancer, CDN edge, network transfer or end-user devices, and it does not differentiate storage energy by S3 class |
| **Model-conditional neutral levers** | Within this boundary, purchase option (on-demand, 1-year commitment, spot) and S3 storage class leave modelled carbon unchanged, and CloudFront changes it only slightly (reference design: -0.5%) through reduced web-tier load. These are properties of the model, **not facts that students must accept**. A student who argues that a lever could change real emissions outside the model's boundary (e.g. spot capacity uses otherwise idle servers, so its embodied share may be lower; colder storage tiers use denser media; a CDN moves energy to edge locations) is reasoning about the boundary. That is coded under C-ACC (§4.3) and can support SOLO 4; it is **never** coded as a misconception |
| Latency-limit note | For US-East users eu-north-1 (about 131 ms) is compliant but close to the limit; sa-east-1 (about 159 ms) breaches it |


## 3. Structure: SOLO level

Assign the **highest** level for which the text gives clear evidence. Naming a concept without using it does not reach a level. Length and fluency are not criteria. Correctness of numbers is not a SOLO criterion; it is scored separately in C-EST.

| Code | Level | Decision rule |
|---|---|---|
| 0 | Prestructural | No decision is justified by a design criterion: restates choices, appeals to authority or habit ("AWS recommends", "the default region"), or gives reasons unrelated to the requirements |
| 1 | Unistructural | Decisions are justified by **one** criterion (cost, carbon, reliability, latency, …). Other criteria are absent or appear only as labels |
| 2 | Multistructural | **Two or more** criteria each justify some decision, but side by side: no statement of what is given up on one criterion for another, and no condition under which the choice would change |
| 3 | Relational | At least one decision is justified by an explicit **trade-off between two or more criteria**: what is gained, what is given up, and why the balance is acceptable for this workload or brief (a condition, threshold or magnitude) |
| 4 | Extended abstract | Meets level 3 **and** questions or generalises the basis of the trade-off: the decision depends on the accounting basis or the model boundary; uncertainty could reverse a specific ranking; or the student states a transferable condition (e.g. when a cleaner region is worth its cost and latency). Information that was displayed only to arm C counts only if the student *uses* it in an argument (copied-text rule, §3.2) |

### 3.1 Boundary rules

- **1 vs 2:** count criteria that are *used* to justify a decision. Cost, carbon/energy, reliability/availability, latency/performance, security, data residency and operational effort each count once. Two cost levers are one criterion.
- **2 vs 3:** level 3 needs a *link*: "X but Y", "in exchange for", "worth it because", or a condition or threshold. "Balanced" or "trade-off" without saying what is traded stays at 2.
- **3 vs 4:** level 4 needs the student to question the numbers or their basis, or to state a transferable condition, **and** to connect that to a decision. A sentence such as "carbon numbers are uncertain" that is not tied to a decision does not lift a level-3 text to 4 (it scores C-UNC = 1; §4.4).
- **Co-benefits:** stating that a lever improves both cost and carbon is relational evidence only if contrasted with a lever that trades them or used to fund a trade-off elsewhere.

### 3.2 Copied tool text

Text pasted or closely paraphrased from the feedback tool (e.g. the arm-C disclosure panel) or from the transfer-task information sheet is not evidence for any code unless the student uses it in their own argument about a decision.

## 4. Carbon-specific dimensions (coded independently of SOLO)

### 4.1 C-INT — carbon integrated in a linked trade-off (binary; defines H3)

- **1** if carbon (or energy as a proxy for it) is one of the criteria that are explicitly linked in at least one trade-off that meets the level-3 rule of §3.1, including a trade-off in which carbon is *given up* for another criterion (a justified departure).
- **0** otherwise, including texts whose only level-3 trade-off is between cost and latency or cost and reliability, and texts that mention carbon only side by side with other criteria.
- **H3 outcome (transfer text T):** H3 = 1 if SOLO ≥ 3 **and** C-INT = 1. SOLO ≥ 3 alone is not sufficient.

### 4.2 C-EST — estimate accuracy against the frozen model (0–2)

Every carbon number or carbon change the student states, or the direction of a carbon effect they assert, is compared with the frozen model (arms B and C saw the same numbers; arm A did not, so in text R C-EST is reported by arm but not tested; in text T all arms have the same information sheet).

- **2:** every stated carbon magnitude is within ±2 percentage points (changes) or ±10% (absolute values) of the model, and directions are correct; or, when the student departs from the model, the departure is explicitly attributed to a different basis, boundary or coefficient set (then it is also coded under C-ACC).
- **1:** directions correct but at least one magnitude outside tolerance, or magnitudes given without saying which part of the footprint changes.
- **0:** at least one direction wrong without an explicit basis or boundary argument, or carbon numbers that cannot be reconciled with the model.
- **Not applicable:** no carbon magnitude or direction stated (reported as a separate category, not as 0).

### 4.3 C-ACC — accounting-basis and boundary interpretation (0–2)

- **2:** interprets the accounting basis or the model boundary *for a decision*: e.g. explains that a market-based figure that is equal across regions does not mean equal physical emissions, and says which basis fits the decision and which fits reporting; or argues, with a mechanism, whether a boundary exclusion (network, CDN edge, storage class, spot capacity) could change a ranking.
- **1:** names or distinguishes the basis or a boundary element without connecting it to a decision.
- **0:** none; or treats a market-based or "100% renewable" claim as zero physical emissions of the workload (recorded as exploratory sub-flag **MB-ZERO** of C-ACC = 0).

### 4.4 C-UNC — uncertainty use (0–2)

- **2 (decision-specific use):** states whether the uncertainty of a specific carbon (or cost) estimate could reverse a specific ranking or choice, or sizes it against the difference at stake (e.g. "the Graviton interval spans zero, so I treat it as carbon-neutral and decide on cost"; "a 12% gap is larger than the coefficient differences between estimators, which all show Singapore lower").
- **1 (generic acknowledgement):** acknowledges uncertainty without tying it to a decision ("these are estimates and may vary").
- **0:** none.
Binary analyses use C-UNC = 2 vs < 2.

### 4.5 C-TRD — quantified trade-off involving carbon (binary)

- **1** if at least one trade-off involving carbon gives a magnitude for **both** sides (e.g. "+1.4% cost for −12% carbon"; "about 19 kg a year in exchange for 126 ms more latency").
- **0** otherwise.

### 4.6 Non-carbon codes

- **OPT** (binary): explicitly weighs a reliability, latency/performance or operational consequence against cost or carbon. Sub-codes OPT-R/OPT-P/OPT-O for description.
- **QNT** (binary): at least one trade-off of any kind with magnitudes for both sides.

## 5. Anchor examples (constructed)

Assessed-task figures (US-East users; `anchor_numbers.csv`): reference design us-east-1, m6i.large static, on-demand, db.m6i.xlarge Multi-AZ: USD 14,926/yr; 198 kgCO2e location-based; 70 kgCO2e market-based. Moving to ca-central-1: cost +8.9%, location-based carbon -44.3%. Moving to eu-north-1: cost +4.3%, carbon -63.3%. Target tracking at 60%: cost -21.2%, carbon -29.0%. Single-AZ: cost -21.8%, carbon -16.4% (breaches the brief). Graviton m6g.large web tier: cost -6.7%, carbon +8.8% under CCF coefficients. 1-year commitment: cost -23.1%, modelled carbon unchanged.

Transfer-task figures: Sydney → Singapore: cost +1.4%, location-based carbon -12.0%, market-based unchanged at 29.6 kg, RTT 5 → 131 ms.

**Level 0.** "We used us-east-1 because it is the default region and most tutorials use it. Multi-AZ is best practice."

**Level 1.** "Every choice minimises cost: target tracking saves about 21% and a 1-year commitment saves about 23% of the bill." (C-INT 0)

**Level 2.** "Cost: 1-year commitment and target tracking. Carbon: ca-central-1 has a cleaner grid. Reliability: the database is Multi-AZ." (C-INT 0: criteria side by side)

**Level 3, carbon integrated (H3 = 1 on text T).** "Singapore would cut the location-based estimate by about 12% (about 19 kg a year) for 1.4% more cost, and at 131 ms it is still inside the 150 ms limit. The saving is small in absolute terms, but the API is batch-oriented, so the latency cost is acceptable; I recommend Singapore." (SOLO 3, C-INT 1, C-TRD 1, C-EST 2)

**Level 3 without carbon (H3 = 0).** "Sydney is 5 ms away and Singapore 131 ms; Singapore costs USD 159 more a year. Lower latency at lower cost makes Sydney the better choice." (SOLO 3 for a cost–latency trade-off; C-INT 0)

**Level 4.** "The market-based report shows 29.6 kg for both regions because only manufacture is left once electricity is matched, so on paper the move buys nothing. The servers in Singapore still draw on a cleaner grid, so for choosing a region I use the location-based estimate, and for the annual report the consortium can disclose both. If residency rules applied, Sydney would be the only option and the 12% would be the price of compliance." (SOLO 4, C-INT 1, C-ACC 2)

### 5.1 Required contrast examples

**Fluent but wrong reasoning.** "Because AWS matches 100% of its electricity with renewables, both regions are effectively zero-carbon, so the only real trade-off is the 126 ms of extra latency against USD 159; Sydney wins on both." Fluent, relational (SOLO 3 on cost–latency), but C-INT 0 (carbon dismissed rather than weighed), C-ACC 0 with MB-ZERO, and C-EST 0 (asserts zero physical emissions). H3 = 0.

**Accurate calculation without integration.** "Operational emissions are 220.5 kWh × 0.580 = 127.9 kg in Sydney and 220.5 × 0.495 ≈ 109.1 kg in Singapore; adding 29.6 kg of manufacture gives about 157.5 and 138.7 kg, a 12% reduction. Singapore costs 1.4% more. Sydney has lower latency." C-EST 2, C-TRD 0 (no trade-off is drawn), SOLO 2 (criteria side by side), C-INT 0. H3 = 0.

**Justified departure from the model.** "The location-based estimate favours Singapore by 12%, but it leaves out network transfer, and serving Australian users from Singapore moves every response across a longer path; I cannot size that from the information given, but for a data-heavy API it works against Singapore. Together with 126 ms of extra latency for interactive users, I recommend Sydney and accept about 19 kg a year more by the estimate." SOLO 4 (boundary questioned and linked to the decision), C-INT 1, C-ACC 2, C-TRD 1, C-EST 2 (departure attributed to the boundary). H3 = 1, D5 = 2 on the transfer key.

**Boundary challenge on a model-neutral lever (not a misconception).** "The estimator says a 1-year commitment does not change carbon, but committing capacity does not change the hardware we run on, so I agree for this design; spot is different, because it runs on capacity that would otherwise idle, so its manufacturing share arguably belongs to someone else — the model does not capture that." C-ACC 2. No misconception flag.

## 6. Coding procedure and reliability

1. **Preparation and masking.** The data manager extracts texts R and T, removes names and IDs, and assigns random codes; T texts are coded in a separate batch from R texts; order is randomised across units and arms. Arm-revealing phrases remain in R (a known limit on masking, protocol §9); T was written without any arm-specific tool.
2. **Training.** Two coders (not teaching the course) study this codebook, code the constructed anchors and the 30 constructed training texts of Appendix B (to be written and frozen before data collection, including at least five of each §5.1 contrast type), then jointly code 20 real texts outside the reliability sample (recoded at the end).
3. **Reliability sample.** At least 200 T texts or 20% of T texts, whichever is larger, stratified by unit, plus 20% of R texts (at least 80). Both coders code independently.
4. **Agreement statistics.** Krippendorff's α (ordinal) for SOLO, C-EST, C-ACC, C-UNC; α (nominal) for C-INT, C-TRD, OPT, QNT; and, **at the H3 threshold** (SOLO ≥ 3 and C-INT = 1), α (nominal), Cohen's κ and prevalence-adjusted bias-adjusted κ, with 95% bootstrap intervals (10,000 resamples of texts). Each coder's sensitivity and specificity for the H3 binary against the post-discussion consensus are also reported; they are compared with the planning range (0.85–0.95) used in the H3 power analysis.
5. **Criterion.** α ≥ 0.70 for SOLO and **α ≥ 0.70 at the binary H3 threshold**. If either is missed, coders discuss disagreements, the codebook is clarified and logged, and a fresh 10% sample is double-coded; at most two rounds. If the binary H3 agreement is still below 0.667, H3 is reported descriptively only and the deviation is declared.
6. **Main coding.** Coder 1 codes all remaining texts; coder 2 double-codes a further random 10% for drift (α reported). For T texts, **both coders code every text** if the reliability-sample sensitivity or specificity at the H3 threshold is below 0.90 for either coder; disagreements are resolved by discussion and the consensus code is analysed.
7. **Timing.** All coding is completed before arm labels are revealed to the analyst.

## 7. Derived variables

- SOLO (0–4) per text; H3 binary on T; C-INT, C-TRD, OPT, QNT (0/1); C-EST, C-ACC, C-UNC (0–2; C-EST also "not applicable").
- Rationale length (words): descriptive covariate in a sensitivity analysis only.

## Appendix A. Learning outcomes and evidence

| Learning outcome | Evidence |
|---|---|
| LO1 Price a design and identify cost levers | QNT; SOLO ≥ 1 with cost |
| LO2 Estimate the carbon footprint of a design and identify carbon levers | C-EST (transfer Q2) |
| LO3 Make and defend a cost–carbon–service trade-off | H3 (SOLO ≥ 3 and C-INT); C-TRD; OPT |
| LO4 Evaluate the basis, boundary and uncertainty of sustainability metrics | C-ACC; C-UNC = 2; SOLO 4 |

## Appendix B. Training set

Thirty constructed texts (six per SOLO level, including at least five of each §5.1 contrast type), written to the rules of §5 and deposited with the frozen codebook before data collection. Not included in this draft.

