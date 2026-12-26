"""Ambiente de desenvolvimento local para Windows, macOS e Linux.

Uso, a partir de qualquer pasta, com qualquer Python 3.13:

    python scripts/dev.py            # oito espécies (exige os PKL; veja ORF_MODELS)
    python scripts/dev.py --seven    # sete espécies, sem Hsap
    python scripts/dev.py --seven --test
    python scripts/dev.py --setup    # só cria/atualiza .venv, sem iniciar

Na primeira execução cria .venv na raiz do repositório e instala
backend/requirements.txt. Depois só reinstala se o requirements.txt mudar.
Os demais argumentos são repassados a scripts/local.py.
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

WANT = (3, 13)  # as versões fixadas em requirements.txt foram validadas nesta versão
ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / '.venv'
REQS = ROOT / 'backend' / 'requirements.txt'
STAMP = VENV / '.requirements.sha256'
WIN = os.name == 'nt'
VENV_PY = VENV / ('Scripts/python.exe' if WIN else 'bin/python')
CHECK = 'import Bio,pandas,numpy,scipy,sklearn,lightgbm,catboost,xgboost'


def version_of(cmd):
    try:
        out = subprocess.run(cmd + ['-c', 'import sys;print("%d.%d"%sys.version_info[:2])'],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def find_python():
    """Devolve o comando de um Python 3.13 ou encerra com instruções."""
    want = '%d.%d' % WANT
    candidates = [[sys.executable], [f'python{want}'], ['python3'], ['python']]
    if WIN:
        candidates.insert(1, ['py', f'-{want}'])
    for cmd in candidates:
        if shutil.which(cmd[0]) or cmd[0] == sys.executable:
            if version_of(cmd) == want:
                return cmd
    sys.exit(f'Python {want} não encontrado. Instale-o '
             '(Windows: python.org ou "winget install Python.Python.3.13"; '
             'macOS: "brew install python@3.13") e rode novamente.')


def run(cmd, **kw):
    print('>', ' '.join(map(str, cmd)), flush=True)
    return subprocess.run(cmd, **kw)


def venv_ok():
    return VENV_PY.exists() and version_of([str(VENV_PY)]) == '%d.%d' % WANT


def ensure_env():
    digest = hashlib.sha256(REQS.read_bytes()).hexdigest()
    pip_ok = venv_ok() and run([str(VENV_PY), '-m', 'pip', '--version'], capture_output=True).returncode == 0
    if not pip_ok:
        # --clear recria um .venv ausente, de outra versão ou criado sem pip
        if run(find_python() + ['-m', 'venv', '--clear', str(VENV)]).returncode:
            sys.exit('Falha ao criar .venv')
    current = STAMP.exists() and STAMP.read_text().strip() == digest
    imports = run([str(VENV_PY), '-c', CHECK], capture_output=True).returncode == 0
    if current and imports:
        return
    if run([str(VENV_PY), '-m', 'pip', 'install', '-r', str(REQS)]).returncode:
        sys.exit('Falha ao instalar dependências (é preciso internet na primeira vez).')
    if run([str(VENV_PY), '-c', CHECK]).returncode:
        sys.exit('Dependências instaladas, mas a importação falhou.')
    STAMP.write_text(digest)


def main():
    args = sys.argv[1:]
    ensure_env()
    runtime = Path(os.environ.get('ORF_RUNTIME_110', VENV / 'runtime56')).resolve()
    if not (runtime / 'sklearn').is_dir() or not (runtime / 'xgboost').is_dir():
        if run([str(VENV_PY), '-m', 'pip', 'install', '--no-deps', '--target', str(runtime),
                'scikit-learn==1.10.0', 'xgboost==3.5.0']).returncode:
            sys.exit('Falha ao instalar o ambiente dos modelos de 56 descritores.')
    os.environ['ORF_RUNTIME_110'] = str(runtime)
    if '--setup' in args:
        print('Ambiente pronto:', VENV_PY)
        return 0
    if '--seven' not in args and not os.environ.get('ORF_MODELS') and not (ROOT / 'backend/weights').is_dir():
        sys.exit('Modo de oito espécies exige os PKL (incluindo Hsap). Defina ORF_MODELS com a pasta deles, '
                 'ou use --seven.')
    try:
        return subprocess.call([str(VENV_PY), str(ROOT / 'scripts' / 'local.py')] + args, cwd=ROOT)
    except KeyboardInterrupt:
        return 0


if __name__ == '__main__':
    sys.exit(main())
