# Publicação no Fly.io

Um único app Fly, orfability-1c5d6e54ad, serve a interface e a API no mesmo endereço: https://orfability-1c5d6e54ad.fly.dev. Ele roda em sjc com 2 CPUs compartilhadas e 2 GB, e para quando ocioso. A primeira visita após um período parado leva alguns segundos enquanto a máquina liga e carrega os modelos. Há cobrança conforme o uso.

## Modelos no volume

Os oito PKL, incluindo Hsap, ficam no volume orf_weights montado em /data/weights, fora da imagem. Publicar não exige os PKL no computador e nunca os apaga. O app confere o SHA-256 de cada arquivo ao iniciar e não sobe se algum faltar ou mudar. scripts/deploy_fly.py recusa publicar em um app sem esse volume.

O volume fica preso a uma máquina e a uma região. Mantenha uma cópia dos oito PKL fora do Fly. Para trocar um modelo, atualize config.json, copie o arquivo novo para /data/weights com fly ssh sftp e publique.

## Publicar

Execute na raiz do repositório, com flyctl autenticado em uma conta da organização rogerio-margis:

~~~shell
flyctl auth login
python scripts/deploy_fly.py
curl https://orfability-1c5d6e54ad.fly.dev/health
~~~

Abra o site, carregue o exemplo e classifique. Em caso de erro, use flyctl logs -a orfability-1c5d6e54ad. Para reverter, publique novamente o commit anterior; o volume não muda.

## API

GET /health indica disponibilidade. POST /predict recebe um array JSON de peptídeos e devolve os votos por espécie. Uma segunda classificação simultânea recebe 503. Requisições da própria página são sempre aceitas. Outras origens precisam estar em ALLOWED_ORIGINS; o padrão inclui localhost e o Surge.

[Documentação do Fly.io](https://fly.io/docs/flyctl/deploy/)
