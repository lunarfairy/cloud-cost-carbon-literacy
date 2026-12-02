# Common unassisted transfer task (all arms)

Part of the preregistration-ready protocol (not yet registered), `protocol.md` §4.4 and §5.4. Every figure below is read from the frozen cost and carbon model by `code/transfer_numbers.py` (`results/transfer_numbers.json`). No student data exist.

## 1. Purpose and administration

- **Construct.** Unassisted, carbon-integrated relational reasoning about a cloud-architecture decision in a context that no arm has seen. The assessed design task (US-East users) measures *assisted performance* with the arm's feedback tool. This task measures what students can do *without* that tool.
- **Who and when.** Every student in all three arms completes the task individually, after the final design submission and before any debrief or access to the arm-C tool. Team-project sites also administer it individually.
- **Conditions.** 35 minutes, closed-tool (no course web tool and no pricing or carbon calculator; a basic arithmetic calculator is allowed), delivered in the LMS quiz engine with identical text in every arm. Tutors read a fixed script and do not answer content questions.
- **Credit.** Completion credit only (identical in every arm). Answers do not affect the course grade, so no arm is advantaged in grading.
- **Information given.** Both accounting estimates are given as text to every student, so that arm C's disclosure panel is not the only source of the accounting distinction. What differs between arms is prior *experience* with the information, not the information available on the day.

## 2. Student-facing text

> **Context.** A university consortium runs a read-heavy research-data API for users in Australia. The current design is: m6i.large web tier with target-tracking scaling at 60%, on-demand pricing, a db.m6i.large PostgreSQL database in **Multi-AZ** mode, S3 Standard storage and no CDN. The brief requires a round-trip time (RTT) of at most **150 ms** from the users and a Multi-AZ database.
>
> **Two candidate regions** for the same design:
>
> | | Sydney (ap-southeast-2) | Singapore (ap-southeast-1) |
> |---|---|---|
> | RTT from users | 5 ms | 131 ms |
> | Annual cost (list price) | USD 11,086 | USD 11,245 |
> | **Estimate 1** (independent estimator; location-based: average grid electricity of the region; includes server manufacture) | 157.5 kgCO2e/yr | 138.6 kgCO2e/yr |
> | **Estimate 2** (provider's report; market-based: electricity use matched by renewable-energy purchases; includes server manufacture) | 29.6 kgCO2e/yr | 29.6 kgCO2e/yr |
>
> Notes supplied with the estimates: the design uses about 220.5 kWh of electricity per year in either region; server manufacture contributes 29.6 kgCO2e/yr in either region; the location-based grid factors are 0.58 (Sydney) and 0.495 (Singapore) kgCO2e/kWh. Neither estimate includes network transfer, CDN edge locations or users' devices.
>
> **Q1 (recommendation).** Under the brief as stated, which region would you recommend? Give your reasons.
>
> **Q2 (estimate).** By roughly what percentage would Estimate 1 change if the API moved from Sydney to Singapore? Which part of the footprint changes, and which does not?
>
> **Q3 (what changes the ranking).** For each change below, say whether your recommendation changes and why.
> (a) The latency limit is tightened to 80 ms.
> (b) The consortium will report its emissions using the market-based method only.
> (c) A new data-residency rule requires the research data to be stored in Australia.
>
> **Q4 (the numbers).** Why do Estimates 1 and 2 disagree? Which one is more informative for *choosing a region*, and which for the consortium's *annual report*? Name one thing that both estimates leave out and say whether it could change the ranking.
>
> **Q5 (final recommendation).** In at most 200 words, write your recommendation to the consortium under the original brief (Q3 changes do not apply). Either region can be the right answer if your justification is sound.

## 3. Scoring key (frozen model values)

| Item | Model value used for scoring |
|---|---|
| Location-based change Sydney → Singapore (Q2) | -12.0% (operational part only; manufacture unchanged at 29.6 kg) |
| Same change under alternative location-based coefficients (not shown to students; for the coder memo) | Boavizta -11.3%; 2025 grid data -17.0% |
| Cost change Sydney → Singapore | +1.4% |
| Market-based change | 0 (both 29.6 kg: only server manufacture remains once all electricity is matched) |
| Q3(a) 80 ms | Singapore (131 ms) breaches the limit; Sydney is the only compliant option |
| Q3(c) residency | Sydney is the only compliant option |
| For reference only | 1-year commitment in Sydney: cost -17.8%, location-based carbon 0.0% (within the estimator's boundary); static provisioning: cost +35.7%, carbon +48.1% |

## 4. Scoring dimensions and anchors

Each dimension is scored 0–2 by coders masked to arm, using the codebook (`codebook.md` §4). The H3 binary uses the holistic SOLO level of Q3 + Q5 together with the carbon-integration flag (§5 below).

**D1 Direction of recommendation (Q1, Q5).** Scored for consistency between the recommendation and the criteria the student states, *not* for picking the lower-carbon region.
- 2: recommendation follows from the stated criteria and respects the brief (both regions are compliant at 150 ms).
- 1: recommendation stated with a reason that is generic or only partly connected to the comparison (e.g. "Sydney is closer").
- 0: no recommendation, or a recommendation that breaches the brief, or one that contradicts the student's own stated criteria.

**D2 Estimate accuracy against the frozen model (Q2).**
- 2: change within ±2 percentage points of -12.0% **and** states that only the operational (electricity) part changes while manufacture does not.
- 1: correct direction with a magnitude outside that band, or correct magnitude without the decomposition. Applying the grid-factor ratio to the whole footprint (about -15%) without separating manufacture scores 1.
- 0: wrong direction or no estimate.

**D3 Why the ranking changes (Q3).**
- 2: for at least two of (a)–(c), identifies the binding condition and explains the mechanism: a hard constraint removes Singapore (a, c); a reporting basis that zeroes electricity emissions removes the regional difference on paper without changing the grid the servers draw on (b).
- 1: correct yes/no answers with reasons for only one item, or reasons that name the change without the mechanism.
- 0: answers without reasons, or reasons that are wrong about the constraint.

**D4 Accounting basis and boundary (Q4).**
- 2: distinguishes location- from market-based accounting, links each to its use (decision vs reporting), and names a boundary exclusion with a reasoned view on whether it could reverse the ranking (e.g. network transfer to Singapore is longer; edge or end-user effects are outside both estimates; uncertainty in grid factors is small relative to a 12% gap or not).
- 1: distinguishes the two bases without linking them to their uses, or names a boundary exclusion without saying whether it matters.
- 0: treats the market-based figure as the workload's physical emissions ("Singapore and Sydney are equally clean"), or no answer.

**D5 Justified departure (Q5, when the student recommends the higher-carbon option, Sydney).**
- 2: the departure is justified by a decision-relevant criterion *with magnitude or condition* (e.g. "Singapore saves about 19 kg a year, 12%, but adds about 126 ms; for an interactive API used in lectures we accept the extra carbon"). Full credit is available; choosing the lower-carbon option is not required.
- 1: a reason is given but it is generic ("latency matters more").
- 0: no reason, or a reason that misstates the trade-off.
- Not applicable when the student recommends Singapore; D5 is then missing and is not counted against the student.

## 5. Link to H3

- **H3 outcome (binary, per student):** 1 if the holistic SOLO level of the Q3 + Q5 text is ≥ 3 **and** carbon is one of the criteria that are explicitly linked in at least one trade-off (codebook flag C-INT = 1); otherwise 0. A level-3 trade-off between cost and latency without carbon scores 0.
- D1–D5 are secondary outcomes, analysed as ordinal scores by arm.
- Missing transfer-task responses are reported by arm; the primary H3 analysis uses observed responses (missing at random given arm, stratum and unit); sensitivity analyses impute 0 (worst case) and use inverse-probability weighting on prior attainment.
