"""Parse the AWS public price-map snapshot into tidy per-region unit prices (USD).
Every value is read from data/raw/aws/*.json; the lookup key is recorded in the output table."""
import os, json, re
import pandas as pd
from config import REGIONS, WEB_TYPES, DB_CLASSES

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "aws")
HOURS = 8760
MONTHS = 12


def _load(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return json.load(f)


def _num(v):
    return float(v["price"]) if isinstance(v, dict) else float(v)


def _find(d, patterns, what):
    """Return (key, price) of the first named key matching any regex in patterns (in order)."""
    for p in patterns:
        rx = re.compile(p)
        for k, v in d.items():
            if " " in k and rx.fullmatch(k):
                return k, _num(v)
    raise KeyError(f"{what}: no key matches {patterns}")


def load_prices():
    rows = []  # (region, item, unit, price, source_file, key)

    def add(region, item, unit, price, src, key):
        rows.append(dict(region=region, item=item, unit=unit, price=price, source_file=src, key=key))

    # --- EC2 on-demand + instance attributes
    attrs = {}
    for code, (loc, *_r) in REGIONS.items():
        src = f"ec2_ondemand_{code}.json"
        d = _load(src)["regions"][loc]
        by_type = {}
        for k, v in d.items():
            it = v.get("Instance Type")
            if it in WEB_TYPES:
                by_type[it] = (k, float(v["price"]), v)
        for it in WEB_TYPES:
            if it in by_type:
                k, p, v = by_type[it]
                add(code, f"ec2_od:{it}", "USD/h", p, src, k)
                attrs[it] = dict(vcpu=int(v["vCPU"]), memory_gib=float(v["Memory"].split()[0]))
            else:
                add(code, f"ec2_od:{it}", "USD/h", float("nan"), src, "NOT OFFERED")
        # --- Compute / EC2-instance savings plans (1-yr, no upfront)
        for it in WEB_TYPES + ["m6i.large", "m6g.large"]:
            src2 = f"sp/{code}_{it}.json"
            path = os.path.join(RAW, src2)
            if not os.path.exists(path):
                add(code, f"sp_compute_1y_nu:{it}", "USD/h", float("nan"), src2, "NOT AVAILABLE (HTTP 404)")
                continue
            d2 = json.load(open(path, encoding="utf-8"))["regions"][loc]
            for lab, key in [("sp_compute_1y_nu", "ComputeSavingsPlans 1 year No Upfront"),
                             ("sp_instance_1y_nu", "EC2InstanceSavingsPlans 1 year No Upfront")]:
                add(code, f"{lab}:{it}", "USD/h", _num(d2[key]), src2, key)
    # de-duplicate (m6i.large/m6g.large are already in WEB_TYPES)
    # --- RDS PostgreSQL instances
    rds = _load("rds_postgresql_ondemand.json")["regions"]
    rst = _load("rds_storage.json")["regions"]
    for code, (loc, *_r) in REGIONS.items():
        for cl in DB_CLASSES:
            fam = cl[3:]
            for az in ["Single-AZ", "Multi-AZ"]:
                k, p = _find(rds[loc], [rf"Database Instance PostgreSQL No license required db {re.escape(fam)} General purpose {az} Current Generation"], f"rds {cl} {az} {loc}")
                add(code, f"rds_od:{cl}:{az}", "USD/h", p, "rds_postgresql_ondemand.json", k)
        for az, lab in [("Single AZ", "Single-AZ"), ("Multi AZ", "Multi-AZ")]:
            k, p = _find(rst[loc], [rf"Database Storage {az} General Purpose-GP3", rf"Database Storage {az} General Purpose"], f"rds storage {az} {loc}")
            add(code, f"rds_storage_gp3:{lab}", "USD/GB-month", p, "rds_storage.json", k)
    # --- S3
    s3 = _load("s3.json")["regions"]
    s3keys = {
        "s3_std_storage": [r"Standard Storage First 50 TB per GB Mo"],
        "s3_ia_storage": [r"Standard Infrequent Access Storage per GB-Mo", r"Standard Infrequent Access Storage.*"],
        "s3_it_frequent": [r"Intelligent Tiering Frequent Access First 50 TB per GB Mo"],
        "s3_it_infrequent": [r"Intelligent Tiering Infrequent Access per GB Mo", r"Intelligent Tiering Infrequent Access.*"],
        "s3_it_archive_instant": [r"Intelligent Tiering Archive Instant Access"],
        "s3_it_monitoring": [r"Per object per month monitoring and automation fee for objects in Intelligent Tiering"],
        "s3_get_std": [r"GET and all other requests per Requests"],
        "s3_put_std": [r"PUT COPY/POST or LIST requests per Requests"],
        "s3_get_ia": [r"GET and all other requests to Standard Infrequent Access per Requests"],
        "s3_put_ia": [r"PUT COPY/POST or LIST requests to Standard Infrequent Access per Requests"],
        "s3_retrieval_ia": [r"Object Retrieval in Standard Infrequent Access per GB"],
        "s3_transition_ia": [r"Lifecycle Transition Requests into Standard Infrequent Access per Requests"],
        "s3_get_it": [r"GET and all other requests to Intelligent Tiering per Requests"],
        "s3_put_it": [r"PUT COPY/POST or LIST requests to Intelligent Tiering per Requests"],
    }
    units = {"s3_std_storage": "USD/GB-month", "s3_ia_storage": "USD/GB-month", "s3_it_frequent": "USD/GB-month",
             "s3_it_infrequent": "USD/GB-month", "s3_it_archive_instant": "USD/GB-month",
             "s3_it_monitoring": "USD/object-month", "s3_retrieval_ia": "USD/GB"}
    for code, (loc, *_r) in REGIONS.items():
        for item, pats in s3keys.items():
            k, p = _find(s3[loc], pats, f"{item} {loc}")
            add(code, item, units.get(item, "USD/request"), p, "s3.json", k)
    # --- Data transfer out to internet (first paid tier; 100 GB/month always-free handled in model)
    dt = _load("datatransfer.json")["regions"]
    for code, (loc, *_r) in REGIONS.items():
        k, p = _find(dt[loc], [r"DataTransfer External Outbound Next 10 TB", r"DataTransfer External Outbound First 10 TB.*", r"DataTransfer External Outbound Next 10 TB.*"], f"dto {loc}")
        add(code, "dto_internet_first10tb", "USD/GB", p, "datatransfer.json", k)
    # --- ALB
    elb = _load("elb.json")["regions"]
    for code, (loc, *_r) in REGIONS.items():
        k, p = _find(elb[loc], [r"Application Load Balancer Hours"], "alb hours")
        add(code, "alb_hour", "USD/h", p, "elb.json", k)
        k, p = _find(elb[loc], [r"Application Load Balancer LCU Hours"], "alb lcu")
        add(code, "alb_lcu_hour", "USD/LCU-h", p, "elb.json", k)
    # --- CloudFront by viewer geography
    cf = _load("cloudfront.json")["regions"]
    for geo in ["United States", "EU", "Australia"]:
        k, p = _find(cf[""], [rf"Regional DT from {geo} to Internet First 10 TB"], f"cf dto {geo}")
        add("cf:" + geo, "cf_dto_first10tb", "USD/GB", p, "cloudfront.json", k)
        k, p = _find(cf[geo], [r"Request HTTPS Methods"], f"cf https {geo}")
        add("cf:" + geo, "cf_https_request", "USD/request", p, "cloudfront.json", k)
    k, p = _find(cf[""], [r"Regional DT from Any to Internet 0 upto 1024"], "cf free tier")
    add("cf:Any", "cf_dto_free_gb_per_month", "GB/month at price", 1024.0 if p == 0 else float("nan"), "cloudfront.json", k)
    # --- Spot (snapshot of current prices)
    spot = json.load(open(os.path.join(RAW, "spot.json"), encoding="utf-8"))
    sp_idx = {}
    for r in spot["config"]["regions"]:
        for t in r["instanceTypes"]:
            for s in t["sizes"]:
                for vc in s["valueColumns"]:
                    if vc["name"] == "linux":
                        try:
                            sp_idx[(r["region"], s["size"])] = float(vc["prices"]["USD"])
                        except (ValueError, KeyError):
                            pass
    for code in REGIONS:
        for it in WEB_TYPES:
            p = sp_idx.get((code, it), float("nan"))
            add(code, f"spot:{it}", "USD/h", p, "spot.json", f"config.regions[{code}].{it}.linux" if p == p else "NOT LISTED")
    df = pd.DataFrame(rows).drop_duplicates(subset=["region", "item"])
    return df, attrs


def price_lookup(df):
    return {(r.region, r.item): r.price for r in df.itertuples()}


if __name__ == "__main__":
    df, attrs = load_prices()
    print(df.shape, df.price.isna().sum())
