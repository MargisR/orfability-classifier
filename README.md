# ORFability Classifier

Interface estática e API Python para classificar FASTA de peptídeos ou ORFs completas com 11 modelos por espécie. A regra por espécie é 6/11, Majority exige 5/8 e Strict exige 8/8. Todos os arquivos selecionados formam um único conjunto, normalizado com uma única tabela Min–Max, de modo que a ordem das sequências não muda as chamadas. A interface envia o conjunto ao servidor em partes e acompanha a análise em segundo plano, sem limite de tempo por requisição. O servidor aceita até 1.000.000 de sequências únicas por análise (ORF_MAX_UNIQUE).

## Organização

- frontend/ contém HTML, CSS, JavaScript e as seis imagens institucionais.
- backend/ contém a aplicação WSGI, cálculo dos descritores, manifesto SHA-256 dos modelos, Dockerfile e fly.toml.
- scripts/ contém os servidores de desenvolvimento e a publicação no Fly.io.
- tests/ contém os testes e votos de referência. Os sete modelos de espécie da edição local ficam em backend/weights7. O modelo humano Hsap permanece privado.

## Desenvolvimento local (Windows, macOS e Linux)

Requer Python 3.13 (as versões em backend/requirements.txt foram validadas nele). Um único comando serve para qualquer sistema, a partir de qualquer pasta:

~~~shell
python scripts/dev.py --seven     # macOS/Linux: python3.13 scripts/dev.py --seven
                                  # Windows:     py -3.13 scripts/dev.py --seven
~~~

Na primeira execução o script cria .venv na raiz, instala as dependências (precisa de internet) e inicia o serviço. Nas seguintes só reinstala se backend/requirements.txt mudar. Todos os argumentos vão para scripts/local.py, então --test também funciona. Use --setup para apenas preparar o ambiente. Os arquivos IniciarLocal*.cmd continuam válidos no Windows, mas não são necessários.

Sem --seven o script usa as oito espécies e exige o modelo Hsap, que é privado e não está no repositório. Aponte ORF_MODELS para a pasta com os oito PKL confiáveis: no PowerShell, $env:ORF_MODELS = "D:\Modelos\PKLs"; no macOS ou Linux, export ORF_MODELS=~/modelos/pkls.

## Local 7 — sete espécies, sem Hsap

Após clonar o repositório, abra IniciarLocal7.cmd no Windows com Python 3.13 instalado. Na primeira execução, o instalador usa a internet para obter dependências se não encontrar um ambiente existente. Para iniciar manualmente em um ambiente com as dependências abaixo, execute:

~~~shell
python scripts/local.py --seven
~~~

Abra http://127.0.0.1:3007 no computador local. A API usa a porta 8767. A análise funciona offline e verifica o SHA-256 dos sete arquivos distribuídos antes de carregar os modelos. Só execute PKL de procedência confiável. Esta edição ignora ORF_MODELS e usa exclusivamente backend/weights7.

As espécies são Scer, Anig, Cele, Dmel, Atha, Osat e Drer, com 11 classificadores cada. TRUE exige 6 de 11 votos por espécie. Majority exige pelo menos 5 de 7 espécies e Strict exige 7 de 7. Os resultados podem diferir da versão completa. Para testar com as portas livres, use python scripts/local.py --seven --test.

## Uso local com oito espécies (requer Hsap)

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

Em produção, um único app no Fly.io serve a interface e a API em https://orfability-1c5d6e54ad.fly.dev, com os modelos em um volume. Consulte [Fly.io](docs/fly.md). O site no Surge continua funcionando até ser desativado. Um frontend na [Vercel](docs/vercel.md) só funciona se a origem dele for adicionada a ALLOWED_ORIGINS.
