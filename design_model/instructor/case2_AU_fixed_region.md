# Worked case 2: Australian users, region fixed by data residency

Relocation is unavailable: the data must stay in ap-southeast-2 (Sydney). The grid factor is therefore fixed and the carbon levers that remain act on how much hardware is provisioned and for how long.

## Which levers matter when relocation is unavailable (all feasible HA starting designs in Sydney)

| Lever | Class (AU, region fixed) | Starting designs | Share lowering cost | Share lowering carbon (primary) | Median cost change | Median carbon change (primary) | Median operational / embodied contribution (pp) |
|---|---|---:|---:|---:|---:|---:|---:|
| Right-size database (xlarge to large) | service-preserving co-benefit | 2700 | 1.00 | 1.00 | -23.1% | -17.9% | -11.2 / -6.9 |
| Target tracking 75% | service-preserving co-benefit | 1080 | 0.67 | 0.67 | -10.3% | -15.6% | -9.5 / -5.8 |
| Target tracking 60% | service-preserving co-benefit | 1080 | 0.67 | 0.67 | -10.1% | -15.3% | -9.4 / -5.7 |
| Scheduled scaling | service-preserving co-benefit | 1080 | 0.67 | 0.67 | -10.0% | -15.3% | -9.4 / -5.7 |
| Target tracking 40% | convention-dependent / contested | 1080 | 0.67 | 0.67 | -9.2% | -14.2% | -8.8 / -5.4 |
| AMD web tier (m6i to m6a) | convention-dependent / contested | 1080 | 1.00 | 1.00 | -3.3% | -11.1% | -8.2 / -2.9 |
| Burstable web tier (m6i to t3) | convention-dependent / contested | 1080 | 0.91 | 0.80 | -3.1% | -3.7% | -6.9 / +3.2 |
| CloudFront on | boundary-dependent small effect | 2700 | 1.00 | 1.00 | -4.9% | -0.8% | -0.7 / -0.0 |
| 1-yr savings plan + RDS RI | cost-only by model construction | 1800 | 1.00 | 0.00 | -22.1% | +0.0% | +0.0 / +0.0 |
| Spot above 2-instance floor | cost-only by model construction | 1800 | 0.67 | 0.00 | -0.1% | +0.0% | +0.0 / +0.0 |
| S3 Standard-IA lifecycle | cost-only by model construction | 1800 | 1.00 | 0.00 | -1.7% | +0.0% | +0.0 / +0.0 |
| S3 Intelligent-Tiering | cost-only by model construction | 1800 | 1.00 | 0.00 | -2.3% | +0.0% | +0.0 / +0.0 |
| Graviton web tier (m6i to m6g) | convention-dependent / contested | 1080 | 1.00 | 0.23 | -6.1% | +3.8% | -2.7 / +7.1 |
| Graviton database (db.m6g) | convention-dependent / contested | 2700 | 1.00 | 0.00 | -4.6% | +4.6% | +0.2 / +4.5 |

## Single levers applied to the Sydney version of the illustrative reference design

Single-AZ is listed for comparison only: it violates the Multi-AZ requirement of the brief.

| Lever applied to the Sydney baseline | Cost change | Carbon change (primary) | Carbon change (no instruments, residual mix) |
|---|---:|---:|---:|
| Target tracking 75% | -21.1% | -28.6% | -27.6% |
| Target tracking 60% | -20.4% | -27.7% | -26.7% |
| Scheduled scaling | -19.8% | -26.8% | -25.8% |
| Target tracking 40% | -18.5% | -25.1% | -24.2% |
| Single-AZ database | -23.2% | -15.9% | -15.5% |
| Right-size database (xlarge to large) | -22.3% | -14.7% | -14.2% |
| AMD web tier (m6i to m6a) | -3.3% | -11.1% | -11.0% |
| CloudFront on | -3.4% | -0.6% | -0.7% |
| 1-yr savings plan + RDS RI | -22.9% | +0.0% | +0.0% |
| Spot above 2-instance floor | -12.4% | +0.0% | +0.0% |
| S3 Standard-IA lifecycle | -1.2% | +0.0% | +0.0% |
| S3 Intelligent-Tiering | -1.7% | +0.0% | +0.0% |
| Burstable web tier (m6i to t3) | +0.9% | +0.2% | -2.2% |
| Graviton web tier (m6i to m6g) | -6.5% | +5.7% | +3.3% |
| Graviton database (db.m6g) | -4.7% | +5.7% | +4.3% |

## Arm C display: baseline and revised design in Sydney

### Baseline (Sydney)

Design: region=ap-southeast-2, web=m6i.large, policy=static, purchase=od, db=db.m6i.xlarge, az=Multi-AZ, s3=std, cdn=0; users: AU

Feasibility: latency 5 ms vs limit 150 ms (ok); web peak utilisation 55% (ok); database peak utilisation 20% (ok); availability class HA (ok)

| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Central | 6,307 | 8,986 | 604 | 443 | 3,029 | 19,370 |

Estimated annual carbon (location-based, CCF method): **273.4 kgCO2e**

Annual cost interval (5th-95th percentile, 1000 draws): 19,370 to 19,370 USD; P(capacity feasible) = 1.00

| Accounting convention | Total kgCO2e | Operational | Embodied (allocated) | Interval (5th-95th) |
|---|---:|---:|---:|---|
| Location-based (CCF grid + CCF embodied) [primary] | 273.4 | 203.6 | 69.9 | 218.1 to 334.4 |
| Location-based (Boavizta grid + embodied) | 232.7 | 196.5 | 36.2 | 189.0 to 287.9 |
| Location-based (Google 2025 grid + CCF embodied) | 234.2 | 164.3 | 69.9 | 186.8 to 283.8 |
| Market-based limit: 2021 list = 0, others location | 273.4 | 203.6 | 69.9 | 218.1 to 334.4 |
| Market-based limit: 2021 list = 0, others residual mix | 385.6 | 315.8 | 69.9 | 336.6 to 440.2 |
| Market-based limit: no instruments (residual mix) | 385.6 | 315.8 | 69.9 | 336.6 to 440.2 |
| Market-based limit: all regions matched | 69.9 | 0.0 | 69.9 | 38.7 to 101.2 |

Primary-method components (kg): web electricity 99.6, database electricity 58.9, S3 electricity 45.00, web hardware 41.9, database hardware 27.9.

Accounting disclosure: location-based rows use annual-average grid factors of the hosting region (attributional). Market-based rows are stylised limiting scenarios (contractual instruments assumed, not verified). The interval is conditional on the frozen price snapshot, the model structure and the stated coefficient ranges.

Not included: CDN edge servers, edge network and CloudFront's own electricity and hardware (only the origin-side effect of the CDN is modelled); Application Load Balancer electricity and hardware (ALB is priced but has no carbon pathway); Internet and inter-region network transmission energy; End-user devices; Data-centre construction, cooling hardware and other non-IT embodied emissions beyond the allocated server share; S3 hardware embodied emissions (S3 has an electricity term only); purchase option and S3 storage class have no carbon pathway; Consequential (marginal) emissions of moving load; all factors are attributional annual averages; Market-based columns are stylised limiting scenarios, not provider-reported values; Tax, support plans, free-tier credits other than the modelled monthly CloudFront/data-transfer allowances.

### Revised (Sydney)

Design: region=ap-southeast-2, web=m6i.large, policy=tt60, purchase=commit1y, db=db.m6i.large, az=Multi-AZ, s3=std, cdn=1; users: AU

Feasibility: latency 5 ms vs limit 150 ms (ok); web peak utilisation 60% (ok); database peak utilisation 40% (ok); availability class HA (ok)

| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Central | 1,792 | 3,194 | 604 | 326 | 2,495 | 8,412 |

Estimated annual carbon (location-based, CCF method): **154.8 kgCO2e**

Annual cost interval (5th-95th percentile, 1000 draws): 8,225 to 8,613 USD; P(capacity feasible) = 1.00

| Accounting convention | Total kgCO2e | Operational | Embodied (allocated) | Interval (5th-95th) |
|---|---:|---:|---:|---|
| Location-based (CCF grid + CCF embodied) [primary] | 154.8 | 125.5 | 29.2 | 126.4 to 188.9 |
| Location-based (Boavizta grid + embodied) | 136.2 | 121.2 | 15.1 | 112.0 to 168.1 |
| Location-based (Google 2025 grid + CCF embodied) | 130.6 | 101.3 | 29.2 | 106.3 to 158.0 |
| Market-based limit: 2021 list = 0, others location | 154.8 | 125.5 | 29.2 | 126.4 to 188.9 |
| Market-based limit: 2021 list = 0, others residual mix | 224.0 | 194.7 | 29.2 | 201.8 to 251.5 |
| Market-based limit: no instruments (residual mix) | 224.0 | 194.7 | 29.2 | 201.8 to 251.5 |
| Market-based limit: all regions matched | 29.2 | 0.0 | 29.2 | 16.2 to 42.4 |

Primary-method components (kg): web electricity 47.9, database electricity 32.7, S3 electricity 45.00, web hardware 15.3, database hardware 14.0.

Accounting disclosure: location-based rows use annual-average grid factors of the hosting region (attributional). Market-based rows are stylised limiting scenarios (contractual instruments assumed, not verified). The interval is conditional on the frozen price snapshot, the model structure and the stated coefficient ranges.

Not included: CDN edge servers, edge network and CloudFront's own electricity and hardware (only the origin-side effect of the CDN is modelled); Application Load Balancer electricity and hardware (ALB is priced but has no carbon pathway); Internet and inter-region network transmission energy; End-user devices; Data-centre construction, cooling hardware and other non-IT embodied emissions beyond the allocated server share; S3 hardware embodied emissions (S3 has an electricity term only); purchase option and S3 storage class have no carbon pathway; Consequential (marginal) emissions of moving load; all factors are attributional annual averages; Market-based columns are stylised limiting scenarios, not provider-reported values; Tax, support plans, free-tier credits other than the modelled monthly CloudFront/data-transfer allowances.

Change from baseline: cost -56.6%; carbon (location-based, CCF) -43.4%

| Convention | Carbon change | of which operational (pp) | of which embodied (pp) | Interval (5th-95th) | P(reduction) |
|---|---:|---:|---:|---|---:|
| Location-based (CCF grid + CCF embodied) [primary] | -43.4% | -28.5 | -14.9 | -45.8% to -40.1% | 1.00 |
| Location-based (Boavizta grid + embodied) | -41.4% | -32.4 | -9.1 | -44.0% to -38.1% | 1.00 |
| Location-based (Google 2025 grid + CCF embodied) | -44.2% | -26.9 | -17.3 | -46.7% to -41.0% | 1.00 |
| Market-based limit: 2021 list = 0, others location | -43.4% | -28.5 | -14.9 | -45.8% to -40.1% | 1.00 |
| Market-based limit: 2021 list = 0, others residual mix | -41.9% | -31.4 | -10.5 | -44.3% to -38.8% | 1.00 |
| Market-based limit: no instruments (residual mix) | -41.9% | -31.4 | -10.5 | -44.3% to -38.8% | 1.00 |
| Market-based limit: all regions matched | -58.2% | +0.0 | -58.2 | -58.2% to -58.1% | 1.00 |

Cost change interval: -57.5% to -55.5% (P(reduction) = 1.00).
