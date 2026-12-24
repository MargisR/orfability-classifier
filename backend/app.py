import os,json,threading,hashlib
import engine
from pathlib import Path
from urllib.parse import urlsplit
ORIGINS=set(os.getenv('ALLOWED_ORIGINS','http://127.0.0.1:3000,http://localhost:3000,https://orfability-classifier.surge.sh').split(','))
LOCK=threading.Lock()
for info in engine.CONFIG.values():
    with (engine.MODELS/info['name']).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest().upper()!=info['sha']:
            raise RuntimeError('Model checksum mismatch: '+info['name'])
# Static frontend, served from a fixed allowlist built at startup (no path traversal possible).
STATIC=Path(os.getenv('ORF_STATIC',engine.ROOT.parent/'frontend'))
TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8',
       '.png':'image/png','.webp':'image/webp','.svg':'image/svg+xml','.ico':'image/x-icon'}
FILES={'/'+f.relative_to(STATIC).as_posix():f for f in STATIC.rglob('*') if f.is_file() and f.suffix in TYPES} if STATIC.is_dir() else {}
if '/index.html' in FILES:FILES['/']=FILES['/index.html']
SECURITY=[('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer')]
VERSION=hashlib.sha256(Path(__file__).read_bytes()+Path(engine.__file__).read_bytes()+json.dumps(engine.CONFIG).encode()).hexdigest()

def application(env,start):
    origin=env.get('HTTP_ORIGIN')
    # Browsers send Origin even on same-origin POSTs: the page served by this app is always allowed.
    same=bool(origin) and urlsplit(origin).netloc==env.get('HTTP_HOST')
    def reply(status,data=b'',mime='application/json'):
        headers=SECURITY+[('Content-Type',mime),('Content-Length',str(len(data))),('Cache-Control','no-store'),('Vary','Origin'),('Access-Control-Allow-Headers','Content-Type'),('Access-Control-Allow-Methods','POST, OPTIONS')]
        if origin in ORIGINS:
            headers.append(('Access-Control-Allow-Origin',origin))
        start(status,headers)
        return [data]
    path=env['PATH_INFO']
    method=env['REQUEST_METHOD']
    if origin and not same and origin not in ORIGINS:return reply('403 Forbidden')
    if path in FILES and method in ('GET','HEAD'):
        f=FILES[path]
        data=f.read_bytes()
        cache='no-cache' if f.suffix in ('.html','.js','.css') else 'public, max-age=86400'
        start('200 OK',SECURITY+[('Content-Type',TYPES[f.suffix]),('Content-Length',str(len(data))),('Cache-Control',cache)])
        return [b'' if method=='HEAD' else data]
    if path=='/health' or (path=='/' and not FILES):return reply('200 OK',json.dumps({'version':VERSION,'ready':True}).encode())
    if path!='/predict':return reply('404 Not Found')
    if method=='OPTIONS':return reply('204 No Content')
    if method!='POST' or env.get('CONTENT_TYPE','').split(';')[0]!='application/json':return reply('400 Bad Request')
    if not LOCK.acquire(False):return reply('503 Service Unavailable')
    try:
        n=int(env.get('CONTENT_LENGTH') or 0)
        if not 0<n<=600_000_001:return reply('413 Payload Too Large')
        peps=json.loads(env['wsgi.input'].read(n))
        if not isinstance(peps,list) or not peps:return reply('400 Bad Request')
        if any(not isinstance(p,str) or not p or set(p)-engine.VALID_AMINO_ACIDS for p in peps):return reply('400 Bad Request')
        result=engine.classify(peps)
        if any(v is None for v in result.values()):return reply('500 Internal Server Error')
        return reply('200 OK',json.dumps(dict(result,normalization='fasta-minmax-v1')).encode())
    except (ValueError,TypeError):return reply('400 Bad Request')
    except Exception as exc:
        print(type(exc).__name__,flush=True)
        return reply('503 Service Unavailable')
    finally:LOCK.release()
