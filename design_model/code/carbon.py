"""Carbon coefficients parsed from the data snapshot (CCF trunk, CCF coefficients repo, Boavizta, Google).
All grid factors are returned in kgCO2e/kWh."""
import os, re, math, functools
import pandas as pd
from config import REGIONS

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
DER = os.path.join(os.path.dirname(__file__), "..", "data", "derived")

# AWS-documented processor of each family (AWS instance-type docs). CCF trunk maps the m6i *sizes* to UNKNOWN
# but m6i.metal to ICELAKE; we use ICELAKE for all m6i sizes (documented deviation from CCF-as-shipped).
FAMILY_ARCH = {"m6i": "ICELAKE", "c6i": "ICELAKE", "m6a": "AMD_EPYC_3RD_GEN", "m6g": "AWS_GRAVITON_2", "t3": "CASCADE_LAKE"}
# Teads/CCF embodied: host vCPU (TR) = largest instance of the family (t3 -> closest family m5, 96 vCPU per CCF doc)
HOST_VCPU = {"m6i": 128, "c6i": 128, "m6a": 192, "m6g": 64, "t3": 96}
# Platform memory and sockets used to reconstruct missing CCF embodied rows (m6a, c6i) with the Teads rule
PLATFORM = {"m6a": (768.0, 2), "c6i": (256.0, 2)}
REGION_COUNTRY = {"us-east-1": "USA", "us-west-2": "USA", "ca-central-1": "CAN", "sa-east-1": "BRA", "eu-west-1": "IRL",
                  "eu-west-3": "FRA", "eu-central-1": "DEU", "eu-north-1": "SWE", "ap-southeast-2": "AUS",
                  "ap-southeast-1": "SGP", "ap-northeast-1": "JPN", "ap-south-1": "IND"}
# co-located Google Cloud region (region-carbon-info 2025), cross-check only; eu-west-1 has no Irish GCP region
REGION_GOOGLE = {"us-east-1": "us-east4", "us-west-2": "us-west1", "ca-central-1": "northamerica-northeast1",
                 "sa-east-1": "southamerica-east1", "eu-west-1": None, "eu-west-3": "europe-west9",
                 "eu-central-1": "europe-west3", "eu-north-1": "europe-north2", "ap-southeast-2": "australia-southeast1",
                 "ap-southeast-1": "asia-southeast1", "ap-northeast-1": "asia-northeast1", "ap-south-1": "asia-south1"}
# Amazon sustainability web page (2021 data): regions "powered by over 95% renewable energy"
MB_LIST_2021 = {"us-east-1", "us-west-2", "ca-central-1", "eu-west-1", "eu-central-1", "eu-west-3", "eu-north-1"}


@functools.lru_cache(maxsize=None)
def _ts(path):
    return open(os.path.join(RAW, path), encoding="utf-8").read()


def ccf_constants():
    t = _ts("ccf/AwsFootprintEstimationConstants.ts")
    core = _ts("ccf/FootprintEstimationConstants.ts")

    def block(name):
        i = t.find(name + ":")
        j = t.find("}", i)
        return dict((k, float(v)) for k, v in re.findall(r"COMPUTE_PROCESSOR_TYPES\.(\w+)\]:\s*([\d.]+)", t[i:j]))

    def scalar(name):
        return float(re.search(name + r":\s*([\d.]+)", t).group(1))

    nerc = dict((k, float(v)) for k, v in re.findall(r"(\w+):\s*(0\.\d+)", core[core.find("US_NERC_REGIONS_EMISSIONS_FACTORS"):]))
    ef = {}
    seg = t[t.find("AWS_EMISSIONS_FACTORS_METRIC_TON_PER_KWH"):]
    for reg, val in re.findall(r"\[AWS_REGIONS\.(\w+)\]:\s*([^,\n]+),", seg):
        code = reg.lower().replace("_", "-")
        val = val.strip()
        if val.startswith("US_NERC_REGIONS_EMISSIONS_FACTORS."):
            val = nerc[val.split(".")[1]]
        ef[code] = float(val) * 1000.0  # t/kWh -> kg/kWh
    mem_gb_chip = block("MEMORY_BY_COMPUTE_PROCESSOR")
    return dict(min_w=block("MIN_WATTS_BY_COMPUTE_PROCESSOR"), max_w=block("MAX_WATTS_BY_COMPUTE_PROCESSOR"),
                mem_gb_chip=mem_gb_chip, pue=scalar("PUE_AVG"), mem_coef=scalar("MEMORY_COEFFICIENT"),
                ssd_wh_tbh=scalar("SSDCOEFFICIENT"), hdd_wh_tbh=scalar("HDDCOEFFICIENT"),
                net_kwh_gb=scalar("NETWORKING_COEFFICIENT"), lifespan_h=scalar("SERVER_EXPECTED_LIFESPAN"),
                rep_s3=scalar(r"\n\s*S3"), rep_rds_maz=scalar("RDS_MULTI_AZ"), ef=ef)


def ccf_old_factors():
    df = pd.read_csv(os.path.join(RAW, "ccf_coefficients/grid-emissions-factors-aws.csv"))
    return {r.Region: r._4 * 1000.0 for r in df.itertuples()}


def boavizta_factors():
    mix = pd.read_csv(os.path.join(RAW, "boavizta/electrical_mix.csv"))
    g = mix[mix["name"] == "gwp"].sort_values("priority")
    out, meta = {}, {}
    for reg, cc in REGION_COUNTRY.items():
        for r in g.itertuples():
            v = getattr(r, cc)
            if pd.notna(v):
                out[reg] = float(v); meta[reg] = f"{r.source} ({r.reference_year}, priority {int(r.priority)})"; break
    return out, meta


def google_factors(fill):
    gg = pd.read_csv(os.path.join(RAW, "google/region_carbon_info_2025.csv"))
    d = dict(zip(gg["Google Cloud Region"], gg["Grid carbon intensity (gCO2eq / kWh)"] / 1000.0))
    out, meta = {}, {}
    for reg, g in REGION_GOOGLE.items():
        if g is None:
            out[reg] = fill[reg]; meta[reg] = "no co-located GCP region; filled with CCF trunk factor"
        else:
            out[reg] = float(d[g]); meta[reg] = g
    return out, meta


def memory_extra_gb(itype, ccf):
    """CCF calculateGigabyteHours per instance-hour (GB), using CCF's EC2_INSTANCE_TYPES largest-size data."""
    fam, size = itype.replace("db.", "").split(".")
    if fam == "t3":
        return 0.0  # CCF skips burstable families
    t = _ts("ccf/AWSInstanceTypes.ts")
    blk = t[t.find("export const EC2_INSTANCE_TYPES"):]
    m = re.search(r"\n\s*'?%s'?:\s*\{(.*?)\n\s*\}," % fam, blk, re.S).group(1)
    sizes = re.findall(r"'?([\w]+)'?:\s*\[(\d+),\s*([\d.]+)", m)
    tbl = {s: (int(v), float(mem)) for s, v, mem in sizes}
    big_v, big_m = list(tbl.values())[-1]
    inst_m = tbl[size][1]
    chips = math.ceil(big_v / 96)
    delta = big_m / chips - ccf["mem_gb_chip"][FAMILY_ARCH[fam]]
    return max(0.0, delta / (big_m / inst_m))


@functools.lru_cache(maxsize=None)
def ccf_embodied_total(fam):
    """Teads/CCF total embodied kgCO2e of the host platform (TE). Missing families reconstructed with the Teads rule."""
    emb = pd.read_csv(os.path.join(RAW, "ccf_coefficients/coefficients-aws-embodied.csv"))
    row = emb[emb["type"] == f"{fam}.large"]
    if len(row):
        return float(row["total"].iloc[0]), "CCF coefficients-aws-embodied.csv"
    # rule fitted on CCF rows (m6i, m5, m6g, c5, c6g, m5a, c5a, t3 reproduce to <0.1 kg):
    # TE = 1000 + 100 * (sockets == 2) + 688.46/496 * (platform_memory_GB - 16)
    mem, sockets = PLATFORM[fam]
    return 1000.0 + (100.0 if sockets == 2 else 0.0) + 688.46 / 496.0 * (mem - 16.0), "reconstructed (Teads rule)"


def boavizta_embodied():
    df = pd.read_csv(os.path.join(DER, "boavizta_embodied_2p5p0.csv"))
    return dict(zip(df.instance_type, df.bz_embedded_kg_per_year / 8760.0))  # kg per instance-hour


def coefficients():
    ccf = ccf_constants()
    bz, bz_meta = boavizta_factors()
    lb_ccf = {r: ccf["ef"][r] for r in REGIONS}
    g25, g_meta = google_factors(lb_ccf)
    old = ccf_old_factors()
    methods = {
        "LB_CCF": lb_ccf,
        "LB_BZ": bz,
        "LB_G25": g25,
        "MB_LIST": {r: (0.0 if r in MB_LIST_2021 else lb_ccf[r]) for r in REGIONS},
        "MB_AMZ": {r: 0.0 for r in REGIONS},
    }
    return dict(ccf=ccf, methods=methods, ccf_old={r: old.get(r) for r in REGIONS}, bz_meta=bz_meta, g_meta=g_meta)


# ============================================================================ residual-mix and allocation extensions
# Residual-mix factors (kgCO2/kWh, direct CO2) for consumption NOT covered by contractual instruments.
# Documentary sources (values transcribed, not downloaded; see data/documentary_sources.csv):
#  AIB European Residual Mixes 2025 (published 28 May 2026, calendar year 2025): IE 0.36874, FR 0.01711, DE 0.70147, SE 0.20856
#  Green-e Residual Mix Emissions Rates 2025 (2023 data, released 29 Jan 2026), eGRID subregion adjusted system mix:
#     SRVC (Virginia/Carolina; us-east-1) 0.273012, NWPP (Northwest; us-west-2) 0.297799
#  Australia: National Greenhouse Accounts residual-mix factor 0.90 kgCO2e/kWh (2025; boundary includes network losses) -> flagged
#  No published residual mix located for CAN, BRA, SGP, JPN, IND: documented fallback = location-based CCF factor (ratio 1.0).
RESIDUAL_MIX = {"us-east-1": (0.273012, "Green-e 2025 residual mix, eGRID SRVC"),
                "us-west-2": (0.297799, "Green-e 2025 residual mix, eGRID NWPP"),
                "eu-west-1": (0.36874, "AIB European Residual Mixes 2025, IE"),
                "eu-west-3": (0.01711, "AIB European Residual Mixes 2025, FR"),
                "eu-central-1": (0.70147, "AIB European Residual Mixes 2025, DE"),
                "eu-north-1": (0.20856, "AIB European Residual Mixes 2025, SE"),
                "ap-southeast-2": (0.90, "Australian NGA residual-mix factor 2025 (includes network losses; flagged)")}


def residual_factors(lb_ccf):
    out, meta = {}, {}
    for r in REGIONS:
        if r in RESIDUAL_MIX:
            out[r], meta[r] = RESIDUAL_MIX[r]
        else:
            out[r], meta[r] = lb_ccf[r], "no residual mix located; fallback = location-based CCF factor"
    return out, meta


def extra_grid_methods(coef):
    """Additional residual-mix market-based grid-factor maps (all kgCO2e/kWh)."""
    lb = coef["methods"]["LB_CCF"]
    res, meta = residual_factors(lb)
    return {"MB_LIST_RES": {r: (0.0 if r in MB_LIST_2021 else res[r]) for r in REGIONS},   # matched list = 0, others residual
            "MB_RES_ALL": dict(res)}, meta                                                  # no instruments anywhere


# Embodied-allocation variants for the processor surface (per instance-hour, kgCO2e)
HOST_MEM_GIB = {"m6i": 512.0, "c6i": 256.0, "m6a": 768.0, "m6g": 256.0, "t3": 384.0}   # largest size of each family (AWS docs)
