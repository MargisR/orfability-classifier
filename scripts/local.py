import os,sys,threading,webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from wsgiref.simple_server import make_server
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
lite = '--seven' in sys.argv
web_port, api_port = (3007,8767) if lite else (3000,8765)
if lite:
    os.environ['ALLOWED_ORIGINS']='http://127.0.0.1:3007,http://localhost:3007'
    import engine
    engine.CONFIG.pop('Hsap')
    assert len(engine.CONFIG)==7
from app import application
with make_server('127.0.0.1',api_port,application) as api, ThreadingHTTPServer(
    ('127.0.0.1',web_port),partial(SimpleHTTPRequestHandler,directory=str(root/'frontend'))) as site:
    threading.Thread(target=api.serve_forever,daemon=True).start()
    print(f'Frontend http://127.0.0.1:{web_port} | API http://127.0.0.1:{api_port}/health | Ctrl+C para encerrar',flush=True)
    if '--test' in sys.argv:
        import runpy
        threading.Thread(target=site.serve_forever,daemon=True).start()
        try:
            runpy.run_path(str(root/'tests/smoke.py'))
        finally:
            site.shutdown()
            api.shutdown()
    else:
        webbrowser.open(f'http://127.0.0.1:{web_port}')
        try:site.serve_forever()
        except KeyboardInterrupt:pass
