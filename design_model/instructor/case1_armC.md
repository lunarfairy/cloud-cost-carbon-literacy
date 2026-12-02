# Worked display, arm C (cost + carbon intervals, component split and accounting disclosure)

Brief: campus portal for users in the US East; round-trip latency limit 150 ms; Multi-AZ database required (failover during exams).

### Baseline design (illustrative reference design)

Design: region=us-east-1, web=m6i.large, policy=static, purchase=od, db=db.m6i.xlarge, az=Multi-AZ, s3=std, cdn=0; users: USE

Feasibility: latency 12 ms vs limit 150 ms (ok); web peak utilisation 55% (ok); database peak utilisation 20% (ok); availability class HA (ok)

| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Central | 5,046 | 6,513 | 556 | 419 | 2,392 | 14,926 |

Estimated annual carbon (location-based, CCF method): **198.0 kgCO2e**

Annual cost interval (5th-95th percentile, 1000 draws): 14,926 to 14,926 USD; P(capacity feasible) = 1.00

| Accounting convention | Total kgCO2e | Operational | Embodied (allocated) | Interval (5th-95th) |
|---|---:|---:|---:|---|
| Location-based (CCF grid + CCF embodied) [primary] | 198.0 | 128.1 | 69.9 | 156.1 to 243.1 |
| Location-based (Boavizta grid + embodied) | 166.0 | 129.8 | 36.2 | 135.0 to 203.6 |
| Location-based (Google 2025 grid + CCF embodied) | 190.4 | 120.5 | 69.9 | 148.8 to 234.6 |
| Market-based limit: 2021 list = 0, others location | 69.9 | 0.0 | 69.9 | 38.7 to 101.2 |
| Market-based limit: 2021 list = 0, others residual mix | 69.9 | 0.0 | 69.9 | 38.7 to 101.2 |
| Market-based limit: no instruments (residual mix) | 165.7 | 95.8 | 69.9 | 132.6 to 200.4 |
| Market-based limit: all regions matched | 69.9 | 0.0 | 69.9 | 38.7 to 101.2 |

Primary-method components (kg): web electricity 62.7, database electricity 37.1, S3 electricity 28.32, web hardware 41.9, database hardware 27.9.

Accounting disclosure: location-based rows use annual-average grid factors of the hosting region (attributional). Market-based rows are stylised limiting scenarios (contractual instruments assumed, not verified). The interval is conditional on the frozen price snapshot, the model structure and the stated coefficient ranges.

Not included: CDN edge servers, edge network and CloudFront's own electricity and hardware (only the origin-side effect of the CDN is modelled); Application Load Balancer electricity and hardware (ALB is priced but has no carbon pathway); Internet and inter-region network transmission energy; End-user devices; Data-centre construction, cooling hardware and other non-IT embodied emissions beyond the allocated server share; S3 hardware embodied emissions (S3 has an electricity term only); purchase option and S3 storage class have no carbon pathway; Consequential (marginal) emissions of moving load; all factors are attributional annual averages; Market-based columns are stylised limiting scenarios, not provider-reported values; Tax, support plans, free-tier credits other than the modelled monthly CloudFront/data-transfer allowances.

### Revised design

Design: region=us-east-1, web=m6i.large, policy=tt60, purchase=commit1y, db=db.m6i.large, az=Multi-AZ, s3=std, cdn=1; users: USE

Feasibility: latency 12 ms vs limit 150 ms (ok); web peak utilisation 60% (ok); database peak utilisation 40% (ok); availability class HA (ok)

| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Central | 1,391 | 2,339 | 556 | 303 | 1,899 | 6,488 |

Estimated annual carbon (location-based, CCF method): **108.2 kgCO2e**

Annual cost interval (5th-95th percentile, 1000 draws): 6,355 to 6,633 USD; P(capacity feasible) = 1.00

| Accounting convention | Total kgCO2e | Operational | Embodied (allocated) | Interval (5th-95th) |
|---|---:|---:|---:|---|
| Location-based (CCF grid + CCF embodied) [primary] | 108.2 | 79.0 | 29.2 | 87.6 to 131.9 |
| Location-based (Boavizta grid + embodied) | 95.1 | 80.1 | 15.1 | 78.4 to 116.2 |
| Location-based (Google 2025 grid + CCF embodied) | 103.6 | 74.3 | 29.2 | 83.1 to 125.9 |
| Market-based limit: 2021 list = 0, others location | 29.2 | 0.0 | 29.2 | 16.2 to 42.4 |
| Market-based limit: 2021 list = 0, others residual mix | 29.2 | 0.0 | 29.2 | 16.2 to 42.4 |
| Market-based limit: no instruments (residual mix) | 88.3 | 59.1 | 29.2 | 74.2 to 103.4 |
| Market-based limit: all regions matched | 29.2 | 0.0 | 29.2 | 16.2 to 42.4 |

Primary-method components (kg): web electricity 30.1, database electricity 20.6, S3 electricity 28.32, web hardware 15.3, database hardware 14.0.

Accounting disclosure: location-based rows use annual-average grid factors of the hosting region (attributional). Market-based rows are stylised limiting scenarios (contractual instruments assumed, not verified). The interval is conditional on the frozen price snapshot, the model structure and the stated coefficient ranges.

Not included: CDN edge servers, edge network and CloudFront's own electricity and hardware (only the origin-side effect of the CDN is modelled); Application Load Balancer electricity and hardware (ALB is priced but has no carbon pathway); Internet and inter-region network transmission energy; End-user devices; Data-centre construction, cooling hardware and other non-IT embodied emissions beyond the allocated server share; S3 hardware embodied emissions (S3 has an electricity term only); purchase option and S3 storage class have no carbon pathway; Consequential (marginal) emissions of moving load; all factors are attributional annual averages; Market-based columns are stylised limiting scenarios, not provider-reported values; Tax, support plans, free-tier credits other than the modelled monthly CloudFront/data-transfer allowances.

### Change

Change from baseline: cost -56.5%; carbon (location-based, CCF) -45.3%

| Convention | Carbon change | of which operational (pp) | of which embodied (pp) | Interval (5th-95th) | P(reduction) |
|---|---:|---:|---:|---|---:|
| Location-based (CCF grid + CCF embodied) [primary] | -45.3% | -24.8 | -20.5 | -47.7% to -41.8% | 1.00 |
| Location-based (Boavizta grid + embodied) | -42.7% | -30.0 | -12.7 | -45.3% to -39.2% | 1.00 |
| Location-based (Google 2025 grid + CCF embodied) | -45.6% | -24.3 | -21.3 | -48.0% to -42.2% | 1.00 |
| Market-based limit: 2021 list = 0, others location | -58.2% | +0.0 | -58.2 | -58.2% to -58.1% | 1.00 |
| Market-based limit: 2021 list = 0, others residual mix | -58.2% | +0.0 | -58.2 | -58.2% to -58.1% | 1.00 |
| Market-based limit: no instruments (residual mix) | -46.7% | -22.2 | -24.5 | -48.8% to -43.2% | 1.00 |
| Market-based limit: all regions matched | -58.2% | +0.0 | -58.2 | -58.2% to -58.1% | 1.00 |

Cost change interval: -57.4% to -55.6% (P(reduction) = 1.00).
