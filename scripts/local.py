import sys,threading,webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from wsgiref.simple_server import make_server
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app import ORIGINS, application

testing='--test' in sys.argv
web_port, api_port=(0,0) if testing else (3000,8765)
with make_server('127.0.0.1',api_port,application) as api, ThreadingHTTPServer(
    ('127.0.0.1',web_port),partial(SimpleHTTPRequestHandler,directory=str(root/'frontend'))) as site:
    site_url=f'http://127.0.0.1:{site.server_port}'
    api_url=f'http://127.0.0.1:{api.server_port}'
    if testing:
        ORIGINS.add(site_url)
    threading.Thread(target=api.serve_forever,daemon=True).start()
    print(f'Frontend {site_url} | API {api_url}/health | Ctrl+C para encerrar',flush=True)
    if testing:
        import runpy
        threading.Thread(target=site.serve_forever,daemon=True).start()
        try:
            runpy.run_path(str(root/'tests/smoke.py'))['smoke'](site_url,api_url)
        finally:
            site.shutdown()
            api.shutdown()
    else:
        webbrowser.open(site_url)
        try:site.serve_forever()
        except KeyboardInterrupt:pass
