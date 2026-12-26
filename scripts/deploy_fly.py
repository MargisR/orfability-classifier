"""Build from an explicit list of files. Models are not shipped: they live on the orf_weights volume."""
import json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'backend'
fly=shutil.which('flyctl') or shutil.which('fly')
if not fly:raise SystemExit('Instale flyctl e execute fly auth login.')
app=os.environ.get('FLY_APP') or next(l.split('"')[1] for l in (src/'fly.toml').read_text().splitlines() if l.startswith('app'))
vols=json.loads(subprocess.run([fly,'volumes','list','-a',app,'--json'],check=True,capture_output=True,text=True).stdout or '[]')
if not any(v.get('name')=='orf_weights' for v in vols):
    raise SystemExit(f'O app {app} não tem o volume orf_weights com os modelos. Veja docs/fly.md antes de publicar.')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    stage=Path(folder)
    for name in ['config.json','engine.py','app.py','jobs.py','requirements.txt','Dockerfile','fly.toml','.dockerignore']:
        shutil.copyfile(src/name,stage/name)
    shutil.copytree(root/'frontend',stage/'frontend',ignore=shutil.ignore_patterns('vercel.json'))
    cmd=[fly,'deploy',stage,'--config',stage/'fly.toml','-a',app,'--remote-only','--ha=false','--wait-timeout','600s']
    subprocess.run([fly,'config','validate','--config',stage/'fly.toml'],check=True)
    subprocess.run(cmd+sys.argv[1:],check=True)
