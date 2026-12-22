from wsgiref.simple_server import make_server
from app import application
print('http://127.0.0.1:8765/health',flush=True)
with make_server('127.0.0.1',8765,application) as server:
    server.serve_forever()
