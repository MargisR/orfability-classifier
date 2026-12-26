import sys,io,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app import application
def call(path,origin,data,status):
    body=json.dumps(data).encode()
    env=dict(PATH_INFO=path,HTTP_ORIGIN=origin,REQUEST_METHOD='POST',CONTENT_TYPE='application/json',CONTENT_LENGTH=str(len(body)),**{'wsgi.input':io.BytesIO(body)})
    replies=[]
    content=application(env,lambda code,h: replies.append((int(code[:3]),dict(h))))[0]
    assert replies[0][0]==status,replies
    if status==200:
        assert replies[0][1]['Access-Control-Allow-Origin']==origin
        return json.loads(content)
origin='http://127.0.0.1:3000'
ref=json.loads((root/'tests/reference.json').read_text())
assert call('/health',origin,[],200)['ready']
call('/predict','https://invalid.example',[],403)
call('/predict',origin,['X'],400)
from unittest.mock import patch
with patch('app.engine.classify',return_value={}) as classify:
    call('/predict',origin,['A']*100001,200)
    classify.assert_called_once()
    assert len(classify.call_args.args[0])==100001
assert call('/predict',origin,ref['peptides'],200)==dict(ref['votes'],normalization='orfability-56-v3')
print('OK: reference, limits and origins')
