import os,sys,threading,webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from wsgiref.simple_server import make_server
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app import application
with make_server('127.0.0.1',8765,application) as api, ThreadingHTTPServer(
    ('127.0.0.1',3000),partial(SimpleHTTPRequestHandler,directory=str(root/'frontend'))) as site:
    threading.Thread(target=api.serve_forever,daemon=True).start()
    print('Frontend http://127.0.0.1:3000 | API http://127.0.0.1:8765/health | Ctrl+C para encerrar',flush=True)
    if '--test' in sys.argv:
        import runpy
        threading.Thread(target=site.serve_forever,daemon=True).start()
        runpy.run_path(str(root/'tests/smoke.py'))
    else:
        webbrowser.open('http://127.0.0.1:3000')
        try:site.serve_forever()
        except KeyboardInterrupt:pass
