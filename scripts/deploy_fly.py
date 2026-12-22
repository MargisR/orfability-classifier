"""Build only from an explicit list of files and verified private models."""
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'backend'
models=Path(os.environ.get('ORF_MODELS',src/'weights'))
fly=shutil.which('flyctl') or shutil.which('fly')
if not fly:raise SystemExit('Instale flyctl e execute fly auth login.')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    stage=Path(folder)
    for name in ['config.json','engine.py','app.py','requirements.txt','Dockerfile','fly.toml','.dockerignore']:
        shutil.copyfile(src/name,stage/name)
    (stage/'weights').mkdir()
    for entry in json.loads((stage/'config.json').read_text()).values():
        dest=stage/'weights'/entry['name']
        shutil.copyfile(models/entry['name'],dest)
        with dest.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest().upper()!=entry['sha']:
                raise ValueError(dest.name)
    subprocess.run([fly,'config','validate','--config',stage/'fly.toml'],check=True)
    subprocess.run([fly,'deploy',stage,'--config',stage/'fly.toml','--remote-only','--ha=false','--wait-timeout','600s'],check=True)
