"""Download the raw data snapshot with provenance (URL, UTC access time, SHA-256).
Single stream, throttled to <= RATE bytes/s. Re-running skips files already present (use --force to refresh)."""
import os, sys, time, hashlib, csv, urllib.parse, datetime, requests
sys.path.insert(0, os.path.dirname(__file__))
from config import REGIONS, WEB_TYPES
ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
RAW = os.path.join(ROOT, "raw"); PROV = os.path.join(ROOT, "provenance.csv")
RATE = 150_000  # bytes/s cap (below the 0.2 MB/s daytime limit)
B = "https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/"
CCF = "https://raw.githubusercontent.com/cloud-carbon-footprint/cloud-carbon-footprint/trunk/"
BZ = "https://raw.githubusercontent.com/Boavizta/boaviztapi/main/"
GG = "https://raw.githubusercontent.com/GoogleCloudPlatform/region-carbon-info/main/"
q = urllib.parse.quote

def targets():
    t = []
    for code, (loc, *_r) in REGIONS.items():
        t.append((f"aws/ec2_ondemand_{code}.json", B + f"ec2/USD/current/ec2-ondemand-without-sec-sel/{q(loc)}/Linux/index.json"))
        for it in WEB_TYPES:
            t.append((f"aws/sp/{code}_{it}.json", B + f"computesavingsplan/USD/current/compute-instance-savings-plan-ec2-calc/{it}/{q(loc)}/Linux/NA/Shared/index.json"))
    for name, path in [("rds_postgresql_ondemand.json", "rds/USD/current/rds-postgresql-ondemand.json"),
                       ("rds_storage.json", "rds/USD/current/rds-storage.json"),
                       ("s3.json", "s3/USD/current/s3.json"),
                       ("s3_intelligent_tiering.json", "s3/USD/current/s3-intelligent-tiering.json"),
                       ("cloudfront.json", "cloudfront/USD/current/cloudfront.json"),
                       ("datatransfer.json", "datatransfer/USD/current/datatransfer.json"),
                       ("elb.json", "elb/USD/current/elb.json"),
                       ("ec2_ondemand_metadata.json", "ec2/USD/current/ec2-ondemand-without-sec-sel/metadata.json")]:
        t.append(("aws/" + name, B + path))
    t.append(("aws/spot.json", "https://website.spot.ec2.aws.a2z.com/spot.json"))
    for p in ["packages/aws/src/domain/AwsFootprintEstimationConstants.ts", "packages/aws/src/lib/AWSRegions.ts",
              "packages/aws/src/lib/ReplicationFactors.ts", "packages/aws/src/lib/AWSInstanceTypes.ts",
              "packages/core/src/embodiedEmissions/EmbodiedEmissionsEstimator.ts",
              "packages/core/src/embodiedEmissions/EmbodiedEmissionsUsage.ts",
              "packages/core/src/FootprintEstimationConstants.ts",
              "packages/aws/src/lib/AWSComputeEstimatesBuilder.ts", "packages/aws/src/lib/AWSMemoryEstimatesBuilder.ts",
              "packages/aws/src/lib/CostAndUsageReports.ts", "packages/core/src/memory/helpers.ts",
              "microsite/docs/HowItWorks/Methodology.md", "microsite/docs/HowItWorks/EmbodiedEmissions.md",
              "microsite/docs/HowItWorks/ClassifyingUsageTypes.md", "microsite/docs/ConfigurationOptions/EmissionsFactors.md"]:
        t.append(("ccf/" + p.split("/")[-1], CCF + p))
    for p in ["boaviztapi/data/archetypes/cloud/aws.csv", "boaviztapi/data/archetypes/server.csv",
              "boaviztapi/data/crowdsourcing/electrical_mix.csv", "boaviztapi/data/factors.yml"]:
        t.append(("boavizta/" + p.split("/")[-1], BZ + p))
    CC = "https://raw.githubusercontent.com/cloud-carbon-footprint/cloud-carbon-coefficients/main/"
    for p in ["output/coefficients-aws-embodied.csv", "output/coefficients-aws-use.csv",
              "data/grid-emissions-factors-aws.csv", "data/aws-instances.csv"]:
        t.append(("ccf_coefficients/" + p.split("/")[-1], CC + p))
    t.append(("google/region_carbon_info_2025.csv", GG + "data/yearly/2025.csv"))
    return t

def fetch(rel, url, force=False):
    dest = os.path.join(RAW, rel)
    if os.path.exists(dest) and not force:
        return None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(4):
        try:
            t0 = time.time(); ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            r = requests.get(url, timeout=120, stream=True)
            if r.status_code != 200:
                return (rel, url, ts, "", 0, f"HTTP {r.status_code}")
            buf = bytearray()
            for ch in r.iter_content(65536):
                buf += ch
                wait = len(buf) / RATE - (time.time() - t0)
                if wait > 0: time.sleep(wait)
            with open(dest, "wb") as f: f.write(buf)
            return (rel, url, ts, hashlib.sha256(buf).hexdigest(), len(buf), "ok")
        except Exception as e:
            time.sleep(5 * (attempt + 1)); err = str(e)
    return (rel, url, ts, "", 0, "ERR " + err[:200])

def main(force=False):
    rows = []
    if os.path.exists(PROV):
        with open(PROV, newline="") as f: rows = list(csv.DictReader(f))
    have = {r["file"]: r for r in rows}
    for rel, url in targets():
        res = fetch(rel, url, force)
        if res is None: continue
        have[rel] = dict(zip(["file", "url", "accessed_utc", "sha256", "bytes", "status"], res))
        print(res[0], res[4], res[5], flush=True)
        time.sleep(0.3)
    with open(PROV, "w", newline="\n") as f:
        w = csv.DictWriter(f, ["file", "url", "accessed_utc", "sha256", "bytes", "status"], lineterminator="\n")
        w.writeheader(); [w.writerow(have[k]) for k in sorted(have)]

if __name__ == "__main__":
    main(force="--force" in sys.argv)
