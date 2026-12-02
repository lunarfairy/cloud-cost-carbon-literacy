"""Hands-on benchmark of the Boavizta API (Study 2).
Starts a local boaviztapi server (pip --target bzlib, PYTHONPATH=bzlib), then times
baseline / instance-switch / region-switch requests and probes whether managed-service
decisions (RDS Multi-AZ, ALB, S3 storage class, CloudFront) can be represented.
The same calls are repeated once against the public demo endpoint for access coding.
Usage: python boavizta_bench.py <out_json>"""
import json, os, subprocess, sys, time, statistics
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'boavizta_benchmark.json')
PORT = 5057
LOCAL = f'http://127.0.0.1:{PORT}'
PUBLIC = 'https://api.boavizta.org'
N_REP = 20
HOURS = 8760  # one year, as in the design model
LOAD = 50     # % average CPU load (illustrative; design model uses its own utilisation profile)

SCEN = [
    ('baseline_m6i_large_USA', {'provider': 'aws', 'instance_type': 'm6i.large', 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
    ('instance_switch_m6g_large_USA', {'provider': 'aws', 'instance_type': 'm6g.large', 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
    ('region_switch_m6i_large_SWE', {'provider': 'aws', 'instance_type': 'm6i.large', 'usage': {'usage_location': 'SWE', 'time_workload': LOAD}}),
]
# Managed-service probes: each is an attempt to express an assignment decision
PROBES = [
    ('rds_class_db.m6i.large', {'provider': 'aws', 'instance_type': 'db.m6i.large', 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
    ('rds_multi_az_flag', {'provider': 'aws', 'instance_type': 'm6i.large', 'multi_az': True, 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
    ('alb_as_instance', {'provider': 'aws', 'instance_type': 'application-load-balancer', 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
    ('s3_class_as_instance', {'provider': 'aws', 'instance_type': 's3.standard_ia', 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
    ('cloudfront_as_instance', {'provider': 'aws', 'instance_type': 'cloudfront', 'usage': {'usage_location': 'USA', 'time_workload': LOAD}}),
]


def gwp(js):
    """Extract total GWP (kgCO2e) value/min/max and the use/embedded split."""
    imp = js.get('impacts', {}).get('gwp', {})
    out = {'unit': imp.get('unit')}
    for ph in ('use', 'embedded'):
        v = imp.get(ph, {})
        if isinstance(v, dict):
            out[ph] = {k: v.get(k) for k in ('value', 'min', 'max')}
        else:
            out[ph] = v
    try:
        out['total_value'] = (out['use']['value'] or 0) + (out['embedded']['value'] or 0)
        out['total_min'] = (out['use']['min'] or 0) + (out['embedded']['min'] or 0)
        out['total_max'] = (out['use']['max'] or 0) + (out['embedded']['max'] or 0)
    except Exception:
        pass
    return out


def call(base, path_variants, body, reps):
    """POST body to the first path variant that answers 200; time reps calls."""
    res = {'attempts': []}
    for path in path_variants:
        url = base + path
        try:
            t0 = time.perf_counter(); r = requests.post(url, json=body, timeout=60); el = time.perf_counter() - t0
        except Exception as e:
            res['attempts'].append({'url': url, 'error': f'{type(e).__name__}: {str(e)[:160]}'}); continue
        res['attempts'].append({'url': url, 'status': r.status_code, 'elapsed_s': round(el, 4), 'body_head': r.text[:300]})
        if r.status_code == 200:
            times = [el]
            for _ in range(reps - 1):
                t0 = time.perf_counter(); r2 = requests.post(url, json=body, timeout=60); times.append(time.perf_counter() - t0)
            js = r.json()
            res.update({'url': url, 'status': 200, 'n_calls': len(times), 'first_call_s': round(times[0], 4),
                        'median_s': round(statistics.median(times), 4), 'max_s': round(max(times), 4),
                        'gwp_kgco2e': gwp(js), 'raw_response': js})
            return res
    res['status'] = res['attempts'][-1].get('status', 'ERR') if res['attempts'] else 'ERR'
    return res


def main():
    rec = {'boaviztapi_install': 'pip install --target bzlib boaviztapi==2.5.0', 'hours': HOURS, 'load_pct': LOAD,
           'note': 'Requests use ?duration=<hours>&criteria=gwp; time_workload is an average load percentage.'}
    env = dict(os.environ, PYTHONPATH=os.path.join(HERE, 'bzlib'), OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    try:
        import importlib.metadata as md
        sys.path.insert(0, os.path.join(HERE, 'bzlib'))
        rec['boaviztapi_version_installed'] = md.version('boaviztapi')
    except Exception as e:
        rec['boaviztapi_version_installed'] = f'unknown ({e})'
    log = open(os.path.join(HERE, 'boavizta_server.log'), 'w', encoding='utf8', newline='\n')
    t_launch = time.perf_counter()
    srv = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'boaviztapi.main:app', '--host', '127.0.0.1', '--port', str(PORT)],
                           env=env, cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
    ready = None
    for _ in range(1200):
        time.sleep(1)
        if srv.poll() is not None:
            break
        try:
            r = requests.get(LOCAL + '/v1/cloud/instance/all_providers', timeout=5)
            if r.status_code == 200:
                ready = time.perf_counter() - t_launch; break
        except Exception:
            pass
    rec['local_server_ready_s'] = round(ready, 1) if ready else None
    rec['local_server_exit_code'] = srv.poll()
    paths = ['/v1/cloud/instance?verbose=false&criteria=gwp&duration=%d' % HOURS,
             '/v1/cloud/?verbose=false&criteria=gwp&duration=%d' % HOURS]
    targets = {'local': LOCAL, 'public_demo': PUBLIC}
    for tname, base in targets.items():
        T = {}
        if tname == 'local' and not ready:
            rec[tname] = {'error': 'server not ready'}; continue
        for p in ('/v1/utils/version', '/v1/cloud/instance/all_providers'):
            try:
                r = requests.get(base + p, timeout=30); T['GET ' + p] = {'status': r.status_code, 'body_head': r.text[:300]}
            except Exception as e:
                T['GET ' + p] = {'error': f'{type(e).__name__}: {str(e)[:160]}'}
        try:
            r = requests.get(base + '/v1/cloud/instance/all_instances?provider=aws', timeout=60)
            inst = r.json() if r.status_code == 200 else []
            T['aws_instance_catalogue'] = {'status': r.status_code, 'n': len(inst),
                                           'has_m6i.large': 'm6i.large' in inst, 'has_m6g.large': 'm6g.large' in inst,
                                           'has_m6a.large': 'm6a.large' in inst, 'has_t3.large': 't3.large' in inst,
                                           'has_c6i.large': 'c6i.large' in inst,
                                           'n_db_prefixed': sum(1 for i in inst if i.startswith('db.')),
                                           'n_matching_elb_s3_cloudfront': sum(1 for i in inst if any(s in i.lower() for s in ('elb', 'load', 's3', 'cloudfront', 'cdn')))}
        except Exception as e:
            T['aws_instance_catalogue'] = {'error': str(e)[:160]}
        try:
            r = requests.get(base + '/openapi.json', timeout=60)
            pths = sorted(r.json().get('paths', {}).keys()) if r.status_code == 200 else []
            T['openapi_paths'] = pths
            T['openapi_paths_matching_managed_services'] = [p for p in pths if any(s in p.lower() for s in ('database', 'rds', 'load', 'balancer', 'storage', 's3', 'cdn', 'cloudfront', 'network'))]
        except Exception as e:
            T['openapi_paths'] = {'error': str(e)[:160]}
        reps = N_REP if tname == 'local' else 5
        T['scenarios'] = {n: call(base, paths, b, reps) for n, b in SCEN}
        T['probes'] = {n: call(base, paths, b, 1) for n, b in PROBES}
        rec[tname] = T
    srv.terminate()
    try:
        srv.wait(20)
    except Exception:
        srv.kill()
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    with open(OUT, 'w', encoding='utf8', newline='\n') as fo:
        json.dump(rec, fo, indent=1)


if __name__ == '__main__':
    main()
