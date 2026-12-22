# ORFability Classifier

Interface estática e API Python para classificar FASTA de peptídeos ou ORFs completas com 11 modelos por espécie. A regra por espécie é 6/11, Consensus exige 5/8 e Conservative exige 8/8. A interface reúne lotes de até 100 mil registros e 64 MB. A normalização Min–Max ocorre em cada lote, portanto a ordem das sequências pode mudar as chamadas.

## Organização

- frontend/ contém HTML, CSS, JavaScript e as seis imagens institucionais.
- backend/ contém a aplicação WSGI, cálculo dos descritores, manifesto SHA-256 dos modelos, Dockerfile e fly.toml.
- scripts/ contém os servidores de desenvolvimento e a publicação no Fly.io.
- tests/ contém os testes e votos de referência. Os oito PKL privados ficam fora do Git.

## Uso local

Neste computador, abra IniciarLocal.cmd. O inicializador procura primeiro o ambiente .venv do projeto e depois o ambiente existente do ORFability. Ele usa a pasta de modelos local já configurada. Encerre os dois serviços com Ctrl+C.

Em outro computador com Python 3.13, execute no PowerShell a partir da raiz do repositório, ajustando o caminho para os oito arquivos originais confiáveis.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
$env:ORF_MODELS = "D:\Modelos\PKLs"
.\.venv\Scripts\python.exe scripts/local.py
~~~

Acesse [a interface](http://127.0.0.1:3000) e [a API](http://127.0.0.1:8765/health). Para rodar separadamente, use python scripts/frontend.py e python backend/local.py em terminais diferentes, com o ambiente ativado. A interface em localhost usa a API local. O Classifier em produção usa o Fly.io.

## Verificação

Com o mesmo ambiente e ORF_MODELS, execute python tests/api.py para verificar a API sem rede. Com as duas portas livres, execute python scripts/local.py --test para iniciar os dois serviços, testar o HTTP e encerrá-los. Com os serviços já ativos, use python tests/smoke.py.

Consulte [Vercel](docs/vercel.md) e [Fly.io](docs/fly.md). O deploy de cada componente é independente. Publicar a API substitui o serviço da aplicação Fly configurada.
