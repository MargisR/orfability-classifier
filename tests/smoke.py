import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError

import sys
lite='--seven' in sys.argv
site='http://127.0.0.1:3007' if lite else 'http://127.0.0.1:3000'
api='http://127.0.0.1:8767' if lite else 'http://127.0.0.1:8765'
ref=json.loads(Path(__file__).with_name('reference.json').read_text())
if lite:ref['votes'].pop('Hsap')
for path in ('/','/app.js','/styles.css'):
    assert urlopen(site+path).status==200
assert json.load(urlopen(api+'/health'))['ready']
try:
    urlopen(Request(api+'/predict',method='OPTIONS',headers={'Origin':'https://example.invalid'}))
    raise AssertionError('unexpected origin allowed')
except HTTPError as err:
    assert err.code==403
headers={'Origin':site,'Content-Type':'application/json'}
with urlopen(Request(api+'/predict',data=json.dumps(ref['peptides']).encode(),headers=headers),timeout=240) as r:
    assert r.headers.get('Access-Control-Allow-Origin')==site
    assert json.load(r)==dict(ref['votes'],normalization='orfability-56-v3')
print('OK: frontend, health, CORS, species, reference votes')
