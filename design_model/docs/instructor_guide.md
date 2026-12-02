# Instructor guide: cost and carbon feedback in a cloud architecture design task

This guide accompanies the calculator (`code/cc_calc.py`) and the generated worked material in `instructor/`.
It describes one teaching sequence. It is not evidence that the sequence improves learning: that question is what the preregistration-ready (not yet registered) trial protocol is designed to test.

## 1. Learning outcomes

By the end of the activity students can:

1. Specify a functional unit for an architecture: the annual workload it must serve, its latency limit, its capacity
   headroom and its availability class.
2. Estimate annual cost by tier and annual carbon by component (operational electricity and allocated embodied
   hardware) for a design that meets the functional unit.
3. Explain why two accounting conventions (location-based and market-based) can rank the same designs differently, and
   which quantities each convention omits.
4. Sort levers into five classes:
   - those that reduce carbon while preserving the service;
   - those that reduce cost only by model construction;
   - those that degrade availability;
   - those that are small and depend on the system boundary;
   - those that depend on the accounting convention.
5. Justify a design choice in writing. The justification names the convention, its boundary and its uncertainty.

## 2. Prerequisites

- **Cloud concepts.** Students should know:
  - EC2 instance families and sizes;
  - Auto Scaling target tracking;
  - the Application Load Balancer;
  - RDS Single-AZ and Multi-AZ deployments;
  - S3 storage classes, CloudFront and AWS regions;
  - how to read an AWS price-list page.
- **Quantitative skills.** Percentages, ratios and reading a 5th-95th percentile interval. No further statistics are needed.
- **Software.** Either Python 3.11 with the packages pinned in `requirements.txt` (students run `cc_calc.py`), or
  instructor-provided tables generated in advance (no software for students).
- **Time.** Two 90-minute sessions, or one session plus homework.

## 3. Brief given to students

Students design the campus web portal described in the brief:

- annual workload: about 116 million page views with a teaching-term and exam-period profile;
- users in the US East;
- round-trip latency limit: 150 ms;
- peak utilisation: at most 95% on the web tier and 80% on the database;
- **Multi-AZ database required**, because the portal must fail over during exam periods.

Under this brief the Multi-AZ class is primary. Single-AZ designs fall outside the functional unit unless the
instructor deliberately relaxes the brief to discuss the trade-off.

## 4. Sequence: predict, compare, revise, justify

1. **Predict (15 min).** Each team writes its baseline design (seven decisions). It predicts the design's annual cost
   and carbon, and states which two decisions it expects to matter most for each.
2. **Compare (20 min).** Teams receive the feedback of their trial arm. Displays generated for one baseline and one
   revision are:
   - `case1_armA.md`: cost only;
   - `case1_armB.md`: cost plus a location-based point estimate;
   - `case1_armC.md`: cost plus intervals, the operational/embodied split, all accounting conventions and the explicit exclusions.

   Teams record where their prediction was wrong.
3. **Revise (25 min).** Teams change at most three decisions and re-run the calculator, or look the new design up in
   the frozen tables. The design must stay feasible: the display reports the latency, capacity and availability checks.
4. **Justify (20 min, written).** In at most 300 words, each team states:
   - the change and its effect on cost and carbon;
   - which accounting convention it used, and why;
   - one quantity the estimate omits (see "Not included" in the arm C display);
   - whether the sign of the carbon change holds across the interval and across conventions.
5. **Transfer (homework or session 2).** Two further exercises:
   - the re-ranking exercise (`reranking_worksheet.md`; answer key in `reranking_answer_key.md`);
   - the fixed-region case (`case2_AU_fixed_region.md`): Australian users, region fixed by data residency, so
     relocation is not available.

## 5. Two defensible answers and credit criteria

There is no single correct design. Two answers are fully defensible under the brief.

**Answer A: stay in the home region and remove over-provisioning.** The team keeps the region, for example because of
an institutional hosting agreement. It replaces static provisioning with target tracking or scheduled scaling,
right-sizes the database, keeps Multi-AZ and buys a one-year commitment. It must say two things:

- the commitment lowers cost but has no carbon pathway in the model;
- the carbon reduction comes from fewer instance-hours, through both electricity and allocated hardware.

**Answer B: relocate to a lower-carbon region within the latency limit**, for example eu-north-1 or ca-central-1. The
team reports the cost premium and the location-based reduction. It must disclose two things:

- under the all-regions-matched market-based limiting scenario the reduction is zero;
- the estimate allocates annual-average (attributional) emissions; it is not the marginal effect of moving load.

| Criterion | Full credit | Partial credit | No credit |
|---|---|---|---|
| Functional unit | All four requirements stated and checked (workload, latency, capacity, Multi-AZ) | One requirement missing | Design infeasible, or Single-AZ without the brief allowing it |
| Cost and carbon reported | Cost by tier; carbon split into operational and embodied | Totals only | Point estimate without units or period |
| Convention and boundary | Names the convention and one omitted component | Names the convention only | Treats one number as "the" footprint |
| Robustness | States whether the sign holds across the interval and the conventions | Mentions uncertainty generically | Claims a reduction that reverses under another stated convention, without saying so |
| Lever reasoning | Separates co-benefit, cost-only, availability-degrading, boundary-dependent and convention-dependent levers | Confuses one class | Presents a cost-only or boundary-dependent lever as a carbon reduction |

Withhold credit for a claim that the CDN or a Graviton instance "reduces carbon" unless the caveat is given:

- In this model the CDN effect is small, and its sign depends on omitted edge and network components.
- The Graviton result depends on the embodied-allocation convention (see the processor sensitivity surface in the supplement).

## 6. Freezing a price and coefficient snapshot

Prices and coefficients change during a term. Freeze them once, so that every student and the marker see the same numbers.

1. At the start of term, run `python code/fetch_data.py --force` once. Archive `data/raw/` together with
   `data/provenance.csv`, which records the URL, UTC access time and SHA-256 of every file.
2. Record the price-map publication dates. `run_all.py` writes them to `results/summary_numbers.json` (`meta.price_map_publication`).
3. Record the coefficient versions:
   - CCF source files (`data/raw/ccf*`);
   - Boavizta API version (2.5.0; see root README.md);
   - Google regional grid file (2025).
4. Pin the software (`requirements.txt`), then run `python code/run_all.py` once to regenerate every table.
5. Do not re-fetch during the term. If a price changes on the provider's site, the frozen snapshot remains the
   reference for marking.
6. Print the snapshot date on every student display and in the assignment brief, for example: "prices and
   coefficients frozen on <date>; values will differ from today's console".
7. When updating for a new term, keep the old snapshot so that results from different terms remain comparable.

## 7. Misconceptions to anticipate

- *"The cheapest design is the greenest."* Cost and carbon are only moderately aligned (Kendall tau_b in the
  supplement). Two equally cheap designs can differ in carbon through the region alone.
- *"Reserved or spot capacity is greener."* The purchase option has no carbon pathway in this model. Spot capacity
  above the 2-instance floor also weakens the peak-capacity guarantee during interruptions.
- *"Single-AZ is a free win."* It lowers both cost and carbon, but it breaks the brief's availability requirement.
- *"Market-based zero means zero emissions."* Market-based values are stylised limiting scenarios. The residual-mix
  variant shows how the ranking changes when contractual instruments are not assumed.
- *"Graviton is always lower-carbon."* The result depends on how hardware emissions are allocated per vCPU and on the
  grid intensity. Treat it as a property of the accounting convention, not a measured performance-per-watt result.

## 8. Files

- `instructor/case1_armA.md`, `case1_armB.md`, `case1_armC.md`, `case1_USE_baseline_vs_revised.json`
- `instructor/case2_AU_fixed_region.md`, `case2_AU_fixed_region.json`
- `instructor/reranking_worksheet.md`, `reranking_answer_key.md`, `reranking_answer_key.csv`
- `code/cc_calc.py` (run `python code/cc_calc.py --help`)
