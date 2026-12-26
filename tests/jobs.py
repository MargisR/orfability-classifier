"""Job API: chunked upload with training-time scaling must give exactly the /predict votes."""
import io, json, random, sys, time
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
from app import application
import jobs, engine

ORIGIN = 'http://127.0.0.1:3000'


def call(method, path, data=None, status=200):
    path, _, query = path.partition('?')
    body = b'' if data is None else json.dumps(data).encode()
    env = dict(PATH_INFO=path, QUERY_STRING=query, HTTP_ORIGIN=ORIGIN, REQUEST_METHOD=method,
               CONTENT_TYPE='application/json', CONTENT_LENGTH=str(len(body)), **{'wsgi.input': io.BytesIO(body)})
    replies = []
    content = application(env, lambda code, h: replies.append(int(code[:3])))[0]
    assert replies[0] == status, (method, path, replies, content[:200])
    return json.loads(content) if content else None


def classify(peps, chunks, job_id):
    call('POST', '/jobs?id=' + job_id)
    for k, part in enumerate(chunks(peps)):
        call('POST', f'/jobs/{job_id}/sequences?index={k}', part)
    call('POST', f'/jobs/{job_id}/run')
    while (s := call('GET', '/jobs/' + job_id))['state'] == 'running':
        time.sleep(0.2)
    assert s['state'] == 'done', s
    out = {sp: [] for sp in engine.CONFIG}
    for i in range(0, len(peps), 1000):
        page = call('GET', f'/jobs/{job_id}/votes?start={i}&end={min(len(peps), i + 1000)}')
        assert page.pop('normalization') == 'orfability-56-v3'
        for sp in out:
            out[sp] += page[sp]
    return out


ref = json.loads((root / 'tests/reference.json').read_text())
votes = classify(ref['peptides'], lambda p: [p], 'ref-1')
assert votes == {sp: ref['votes'][sp] for sp in votes}, 'reference votes differ'

# Uneven chunks, duplicates within and across chunks, one constant-free random set.
random.seed(7)
aa = engine.AMINO_ACIDS
base = [''.join(random.choices(aa, k=random.randint(5, 400))) for _ in range(2500)]
peps = base + random.sample(base, 300)
random.shuffle(peps)
cuts = [0, 1, 700, 701, 1900, len(peps)]
chunked = classify(peps, lambda p: [p[a:b] for a, b in zip(cuts, cuts[1:])], 'eq-1')
whole = call('POST', '/predict', peps)
whole.pop('normalization')
assert chunked == whole, 'chunked job differs from single-batch /predict'

# Retries are idempotent, gaps are refused, a second analysis is refused while one uploads.
call('POST', '/jobs?id=retry-1')
call('POST', '/jobs?id=retry-1')
call('POST', '/jobs/retry-1/sequences?index=0', ['MK', 'MA'])
s = call('POST', '/jobs/retry-1/sequences?index=0', ['MK', 'MA'])
assert s['received'] == 2 and s['unique'] == 2, s
call('POST', '/jobs/retry-1/sequences?index=5', ['MK'], status=409)
call('POST', '/jobs?id=other-1', status=409)
call('GET', '/jobs/missing-1', status=404)
call('POST', '/jobs/retry-1/sequences?index=1', ['MX'], status=400)

# Unique-sequence limit.
jobs.CURRENT = None
limit, jobs.MAX_UNIQUE = jobs.MAX_UNIQUE, 3
call('POST', '/jobs?id=limit-1')
call('POST', '/jobs/limit-1/sequences?index=0', ['MK', 'MA', 'MK'])
err = call('POST', '/jobs/limit-1/sequences?index=1', ['MC', 'MD'], status=413)
assert 'unique sequences' in err['error']
jobs.MAX_UNIQUE = limit
print('OK: job votes match /predict, retries, order, busy, missing, limits')
