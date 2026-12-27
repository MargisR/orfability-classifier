import json
import os
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError


def smoke(site,api):
    ref_path=Path(os.environ.get('ORF_TEST_REFERENCE',Path(__file__).with_name('reference.json')))
    ref=json.loads(ref_path.read_text())
    for path in ('/','/app.js','/styles.css'):
        with urlopen(site+path) as r:
            assert r.status==200
    with urlopen(api+'/health') as r:
        health=json.load(r)
    assert health['ready'] and health['normalization']=='orfability-56-v3' and health['features']==56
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


if __name__=='__main__':
    same_origin=os.environ.get('ORF_TEST_URL')
    smoke(same_origin or 'http://127.0.0.1:3000',same_origin or 'http://127.0.0.1:8765')
