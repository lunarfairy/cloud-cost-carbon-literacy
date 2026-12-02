"""Shared configuration: regions, instance menus, user locations. Shared configuration for the three-tier design space."""
REGIONS = {  # code: (price-map location name, lat, lon, continent group)
    "us-east-1": ("US East (N. Virginia)", 38.95, -77.45, "North America"),
    "us-west-2": ("US West (Oregon)", 45.84, -119.70, "North America"),
    "ca-central-1": ("Canada (Central)", 45.50, -73.57, "North America"),
    "sa-east-1": ("South America (Sao Paulo)", -23.55, -46.63, "South America"),
    "eu-west-1": ("EU (Ireland)", 53.35, -6.26, "Europe"),
    "eu-west-3": ("EU (Paris)", 48.86, 2.35, "Europe"),
    "eu-central-1": ("EU (Frankfurt)", 50.11, 8.68, "Europe"),
    "eu-north-1": ("EU (Stockholm)", 59.33, 18.07, "Europe"),
    "ap-southeast-2": ("Asia Pacific (Sydney)", -33.87, 151.21, "Asia-Pacific"),
    "ap-southeast-1": ("Asia Pacific (Singapore)", 1.35, 103.82, "Asia-Pacific"),
    "ap-northeast-1": ("Asia Pacific (Tokyo)", 35.68, 139.69, "Asia-Pacific"),
    "ap-south-1": ("Asia Pacific (Mumbai)", 19.08, 72.88, "Asia-Pacific"),
}
# web tier menu (D2): family -> (label, CCF microarchitecture key resolved from AWSInstanceTypes.ts, arch)
WEB_FAMILIES = {"m6i": "x86 Intel general purpose", "m6a": "x86 AMD general purpose",
                "m6g": "Graviton2 general purpose", "t3": "x86 Intel burstable",
                "c6i": "x86 Intel compute optimised"}
WEB_SIZES = ["large", "xlarge", "2xlarge"]
WEB_TYPES = [f"{f}.{s}" for f in WEB_FAMILIES for s in WEB_SIZES]
DB_CLASSES = ["db.m6i.large", "db.m6i.xlarge", "db.m6g.large", "db.m6g.xlarge"]
# user populations for latency scenarios (representative population centre)
USER_SCENARIOS = {"AU": ("Users in Australia (Sydney)", -33.87, 151.21),
                  "WEU": ("Users in Western Europe (Paris)", 48.86, 2.35),
                  "USE": ("Users in US East (New York)", 40.71, -74.01)}
LATENCY_THRESHOLDS_MS = [None, 150, 80]
