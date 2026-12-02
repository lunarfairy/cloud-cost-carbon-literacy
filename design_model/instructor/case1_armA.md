# Worked display, arm A (cost feedback only)

Brief: campus portal for users in the US East; round-trip latency limit 150 ms; Multi-AZ database required (failover during exams).

### Baseline design (illustrative reference design)

Design: region=us-east-1, web=m6i.large, policy=static, purchase=od, db=db.m6i.xlarge, az=Multi-AZ, s3=std, cdn=0; users: USE

Feasibility: latency 12 ms vs limit 150 ms (ok); web peak utilisation 55% (ok); database peak utilisation 20% (ok); availability class HA (ok)

| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Central | 5,046 | 6,513 | 556 | 419 | 2,392 | 14,926 |

### Revised design

Design: region=us-east-1, web=m6i.large, policy=tt60, purchase=commit1y, db=db.m6i.large, az=Multi-AZ, s3=std, cdn=1; users: USE

Feasibility: latency 12 ms vs limit 150 ms (ok); web peak utilisation 60% (ok); database peak utilisation 40% (ok); availability class HA (ok)

| Annual cost (USD) | Web tier | Database | S3 | Load balancer | Egress/CDN | Total |
|---|---:|---:|---:|---:|---:|---:|
| Central | 1,391 | 2,339 | 556 | 303 | 1,899 | 6,488 |

### Change

Change from baseline: cost -56.5%
