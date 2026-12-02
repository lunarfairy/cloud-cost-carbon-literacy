# Re-ranking exercise (worksheet)

Five designs meet the same brief (US East users, 150 ms, Multi-AZ database). They differ only in hosting region and, for D5, processor.

| Design | Region | Web | Database | Annual cost (USD) |
|---|---|---|---|---:|
| D1 | us-east-1 | m6i.large | db.m6i.large | 8,642 |
| D2 | us-west-2 | m6i.large | db.m6i.large | 8,642 |
| D3 | eu-north-1 | m6i.large | db.m6i.large | 8,930 |
| D4 | eu-west-3 | m6i.large | db.m6i.large | 9,559 |
| D5 | ca-central-1 | m6g.large | db.m6g.large | 8,505 |

1. Predict: rank the five designs from lowest to highest annual carbon. Write down the information you used.
2. Compare: rank them again using (a) location-based annual-average grid factors and (b) a market-based limiting scenario in which every region's electricity is matched by contractual instruments. Use the calculator (`python design_model/code/cc_calc.py ...`) or the table your instructor provides.
3. Revise: which ranking would you use to justify a hosting choice to the university's sustainability office, and why? Which pairs change order, and which pairs become ties?
4. Justify: write at most 150 words naming the convention, its system boundary and one quantity it omits.
