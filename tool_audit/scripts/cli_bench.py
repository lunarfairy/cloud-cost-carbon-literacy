"""Hands-on check of IaC estimators (C3X cost, GreenOps carbon+cost, Infracost cost) on a
three-tier AWS test design and one-decision variants mirroring the design model's decisions.
Terraform HCL and plan JSON are written by this script (no terraform binary; the plan JSON is
hand-built in Terraform's documented format_version 1.2 layout and is labelled synthetic).
Usage: python cli_bench.py <out_json>"""
import json, os, subprocess, sys, time, copy, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, 'bin')
WORK = os.path.join(HERE, 'iac_variants')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'cli_benchmark.json')
C3X = os.environ.get('C3X_BIN') or shutil.which('c3x') or os.path.join(BIN, 'c3x')
GOPS = os.environ.get('GREENOPS_BIN') or shutil.which('greenops') or os.path.join(BIN, 'greenops')
INF = os.environ.get('INFRACOST_BIN') or shutil.which('infracost') or os.path.join(BIN, 'infracost')

BASE = dict(region='us-east-1', web_type='m6i.large', asg_min=2, asg_max=6, asg_desired=3, tt_target=60.0,
            market='on-demand', db_class='db.m6i.large', multi_az=True, s3_class='STANDARD_IA', cdn=True,
            web_as_instances=False)
VARIANTS = {
    'V0_baseline': {},
    'D1_region_eu-north-1': {'region': 'eu-north-1'},
    'D2_web_m6g.large': {'web_type': 'm6g.large'},
    'D3_scaling_tt75': {'tt_target': 75.0},
    'D3b_scaling_desired2': {'asg_desired': 2},
    'D4_purchase_spot': {'market': 'spot'},
    'D5_db_single_az': {'multi_az': False},
    'D5b_db_m6g.large': {'db_class': 'db.m6g.large'},
    'D6_s3_intelligent_tiering': {'s3_class': 'INTELLIGENT_TIERING'},
    'D7_cdn_off': {'cdn': False},
    # web tier expressed as fixed aws_instance resources (what instance-only estimators can read)
    'W0_instances_baseline': {'web_as_instances': True},
    'W1_instances_eu-north-1': {'web_as_instances': True, 'region': 'eu-north-1'},
    'W2_instances_m6g.large': {'web_as_instances': True, 'web_type': 'm6g.large'},
}


def hcl(p):
    web = ''
    if p['web_as_instances']:
        web = f'''
resource "aws_instance" "web" {{
  count         = {p['asg_desired']}
  ami           = "ami-00000000000000000"
  instance_type = "{p['web_type']}"
}}
'''
    else:
        mkt = '''
  instance_market_options {
    market_type = "spot"
  }''' if p['market'] == 'spot' else ''
        web = f'''
resource "aws_launch_template" "web" {{
  name_prefix   = "web-"
  image_id      = "ami-00000000000000000"
  instance_type = "{p['web_type']}"{mkt}
}}

resource "aws_autoscaling_group" "web" {{
  min_size         = {p['asg_min']}
  max_size         = {p['asg_max']}
  desired_capacity = {p['asg_desired']}
  vpc_zone_identifier = ["subnet-00000000000000001", "subnet-00000000000000002"]
  launch_template {{
    id      = aws_launch_template.web.id
    version = "$Latest"
  }}
}}

resource "aws_autoscaling_policy" "cpu" {{
  name                   = "cpu-target"
  autoscaling_group_name = aws_autoscaling_group.web.name
  policy_type            = "TargetTrackingScaling"
  target_tracking_configuration {{
    predefined_metric_specification {{
      predefined_metric_type = "ASGAverageCPUUtilization"
    }}
    target_value = {p['tt_target']}
  }}
}}
'''
    cdn = '''
resource "aws_cloudfront_distribution" "site" {
  enabled = true
  origin {
    domain_name = aws_lb.web.dns_name
    origin_id   = "alb"
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }
  default_cache_behavior {
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "alb"
    viewer_protocol_policy = "redirect-to-https"
    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }
  }
  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
  viewer_certificate {
    cloudfront_default_certificate = true
  }
}
''' if p['cdn'] else ''
    s3rule = f'''
resource "aws_s3_bucket_lifecycle_configuration" "media" {{
  bucket = aws_s3_bucket.media.id
  rule {{
    id     = "tiering"
    status = "Enabled"
    filter {{}}
    transition {{
      days          = {30 if p['s3_class'] == 'STANDARD_IA' else 0}
      storage_class = "{p['s3_class']}"
    }}
  }}
}}
'''
    return f'''provider "aws" {{
  region = "{p['region']}"
}}

resource "aws_lb" "web" {{
  name               = "web-alb"
  load_balancer_type = "application"
  subnets            = ["subnet-00000000000000001", "subnet-00000000000000002"]
}}
{web}
resource "aws_db_instance" "db" {{
  identifier        = "appdb"
  engine            = "postgres"
  instance_class    = "{p['db_class']}"
  allocated_storage = 100
  storage_type      = "gp3"
  multi_az          = {str(p['multi_az']).lower()}
  username          = "app"
  password          = "placeholder-not-a-secret"
}}

resource "aws_s3_bucket" "media" {{
  bucket = "course-media-bucket-example"
}}
{s3rule}{cdn}'''


def plan_json(p):
    """Synthetic Terraform plan JSON (format_version 1.2 layout) for the same design."""
    res = []

    def add(addr, typ, vals):
        res.append({'address': addr, 'mode': 'managed', 'type': typ, 'name': addr.split('.')[-1].split('[')[0],
                    'provider_name': 'registry.terraform.io/hashicorp/aws', 'schema_version': 0, 'values': vals})
    add('aws_lb.web', 'aws_lb', {'name': 'web-alb', 'load_balancer_type': 'application'})
    if p['web_as_instances']:
        for i in range(p['asg_desired']):
            add(f'aws_instance.web[{i}]', 'aws_instance', {'ami': 'ami-00000000000000000', 'instance_type': p['web_type']})
    else:
        lt = {'name_prefix': 'web-', 'image_id': 'ami-00000000000000000', 'instance_type': p['web_type'],
              'instance_market_options': ([{'market_type': 'spot'}] if p['market'] == 'spot' else [])}
        add('aws_launch_template.web', 'aws_launch_template', lt)
        add('aws_autoscaling_group.web', 'aws_autoscaling_group', {'min_size': p['asg_min'], 'max_size': p['asg_max'],
            'desired_capacity': p['asg_desired'], 'launch_template': [{'version': '$Latest'}]})
        add('aws_autoscaling_policy.cpu', 'aws_autoscaling_policy', {'policy_type': 'TargetTrackingScaling',
            'target_tracking_configuration': [{'target_value': p['tt_target'], 'predefined_metric_specification': [{'predefined_metric_type': 'ASGAverageCPUUtilization'}]}]})
    add('aws_db_instance.db', 'aws_db_instance', {'engine': 'postgres', 'instance_class': p['db_class'], 'allocated_storage': 100,
        'storage_type': 'gp3', 'multi_az': p['multi_az']})
    add('aws_s3_bucket.media', 'aws_s3_bucket', {'bucket': 'course-media-bucket-example'})
    add('aws_s3_bucket_lifecycle_configuration.media', 'aws_s3_bucket_lifecycle_configuration',
        {'rule': [{'id': 'tiering', 'status': 'Enabled', 'transition': [{'days': 30 if p['s3_class'] == 'STANDARD_IA' else 0, 'storage_class': p['s3_class']}]}]})
    if p['cdn']:
        add('aws_cloudfront_distribution.site', 'aws_cloudfront_distribution', {'enabled': True, 'price_class': 'PriceClass_All'})
    rc = [{'address': r['address'], 'mode': 'managed', 'type': r['type'], 'name': r['name'], 'provider_name': r['provider_name'],
           'change': {'actions': ['create'], 'before': None, 'after': r['values'], 'after_unknown': {}, 'before_sensitive': False, 'after_sensitive': {}}}
          for r in res]
    return {'format_version': '1.2', 'terraform_version': '1.7.5', 'planned_values': {'root_module': {'resources': res}},
            'resource_changes': rc,
            'configuration': {'provider_config': {'aws': {'name': 'aws', 'full_name': 'registry.terraform.io/hashicorp/aws',
                              'expressions': {'region': {'constant_value': p['region']}}}}, 'root_module': {'resources': []}},
            'errored': False, '_note': 'synthetic plan JSON written by cli_bench.py; not produced by terraform'}


def run(cmd, cwd, env, timeout=600):
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, encoding='utf8', errors='replace')
        return {'cmd': ' '.join(cmd), 'rc': p.returncode, 'wall_s': round(time.perf_counter() - t0, 3),
                'stdout': p.stdout[-60000:], 'stderr': p.stderr[-6000:]}
    except Exception as e:
        return {'cmd': ' '.join(cmd), 'rc': None, 'wall_s': round(time.perf_counter() - t0, 3), 'error': f'{type(e).__name__}: {str(e)[:300]}'}


def jload(s):
    try:
        i = s.find('{')
        return json.loads(s[i:]) if i >= 0 else None
    except Exception:
        return None


def main():
    os.makedirs(WORK, exist_ok=True)
    env = dict(os.environ)
    env['C3X_NO_TELEMETRY'] = '1'
    env.pop('INFRACOST_API_KEY', None)
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    rec = {'base_design': BASE, 'variants': {}}
    rec['versions'] = {'c3x': run([C3X, '--version'], HERE, env), 'greenops': run([GOPS, '--version'], HERE, env),
                       'infracost': run([INF, '--version'], HERE, env)}
    for name, delta in VARIANTS.items():
        p = dict(BASE, **delta)
        d = os.path.join(WORK, name)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'main.tf'), 'w', encoding='utf8', newline='\n').write(hcl(p))
        json.dump(plan_json(p), open(os.path.join(d, 'plan.json'), 'w', encoding='utf8', newline='\n'), indent=1)
        v = {'params': p}
        v['c3x_hcl'] = run([C3X, 'estimate', '--path', d, '--format', 'json'], d, env)
        v['c3x_hcl']['parsed'] = jload(v['c3x_hcl'].get('stdout', ''))
        v['greenops_plan'] = run([GOPS, 'diff', os.path.join(d, 'plan.json'), '--format', 'json'], d, env)
        v['greenops_plan']['parsed'] = jload(v['greenops_plan'].get('stdout', ''))
        if name in ('V0_baseline', 'D1_region_eu-north-1'):
            v['infracost_hcl_no_key'] = run([INF, 'breakdown', '--path', d, '--format', 'json', '--no-color'], d, env, timeout=300)
        rec['variants'][name] = v
        json.dump(rec, open(OUT, 'w', encoding='utf8', newline='\n'), indent=1)
    # GreenOps what-if command on single instances (no plan file)
    rec['greenops_estimate'] = {f'{r}_{t}': run([GOPS, 'estimate', 'aws', r, t, '--format', 'json'], HERE, env)
                                for r, t in [('us-east-1', 'm6i.large'), ('us-east-1', 'm6g.large'), ('eu-north-1', 'm6i.large'), ('us-east-1', 'db.m6i.large')]}
    rec['greenops_coverage'] = run([GOPS, '--coverage'], HERE, env)
    rec['c3x_supported'] = run([C3X, 'supported-resources'], HERE, env)
    json.dump(rec, open(OUT, 'w', encoding='utf8', newline='\n'), indent=1)


if __name__ == '__main__':
    main()
