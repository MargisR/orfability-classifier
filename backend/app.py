import os,json,threading,hashlib
import engine
from pathlib import Path
ORIGINS=set(os.getenv('ALLOWED_ORIGINS','http://127.0.0.1:3000,http://localhost:3000,https://orfability-classifier.surge.sh').split(','))
LOCK=threading.Lock()
for info in engine.CONFIG.values():
    with (engine.MODELS/info['name']).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest().upper()!=info['sha']:
            raise RuntimeError('Model checksum mismatch: '+info['name'])
VERSION=hashlib.sha256(Path(__file__).read_bytes()+Path(engine.__file__).read_bytes()+json.dumps(engine.CONFIG).encode()).hexdigest()

def application(env,start):
    origin=env.get('HTTP_ORIGIN')
    def reply(status,data=b'',mime='application/json'):
        headers=[('Content-Type',mime),('Content-Length',str(len(data))),('Cache-Control','no-store'),('Vary','Origin'),('Access-Control-Allow-Headers','Content-Type'),('Access-Control-Allow-Methods','POST, OPTIONS')]
        if origin in ORIGINS:
            headers.append(('Access-Control-Allow-Origin',origin))
        start(status,headers)
        return [data]
    path=env['PATH_INFO']
    method=env['REQUEST_METHOD']
    if origin and origin not in ORIGINS:return reply('403 Forbidden')
    if path in ('/','/health'):return reply('200 OK',json.dumps({'version':VERSION,'ready':True}).encode())
    if path!='/predict':return reply('404 Not Found')
    if method=='OPTIONS':return reply('204 No Content')
    if method!='POST' or env.get('CONTENT_TYPE','').split(';')[0]!='application/json':return reply('400 Bad Request')
    if not LOCK.acquire(False):return reply('503 Service Unavailable')
    try:
        n=int(env.get('CONTENT_LENGTH') or 0)
        if not 0<n<=64000000:return reply('413 Payload Too Large')
        peps=json.loads(env['wsgi.input'].read(n))
        if not isinstance(peps,list) or not peps:return reply('400 Bad Request')
        if len(peps)>100000:return reply('413 Payload Too Large')
        if any(not isinstance(p,str) or not p or set(p)-engine.VALID_AMINO_ACIDS for p in peps):return reply('400 Bad Request')
        result=engine.classify(peps)
        if any(v is None for v in result.values()):return reply('500 Internal Server Error')
        return reply('200 OK',json.dumps(dict(result,normalization='fasta-minmax-v1')).encode())
    except (ValueError,TypeError):return reply('400 Bad Request')
    except Exception as exc:
        print(type(exc).__name__,flush=True)
        return reply('503 Service Unavailable')
    finally:LOCK.release()
