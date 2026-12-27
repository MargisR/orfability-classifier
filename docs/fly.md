# Publicação no Fly.io

Um único app Fly, orfability-1c5d6e54ad, serve a interface e a API no mesmo endereço: https://orfability-1c5d6e54ad.fly.dev. Ele roda em sjc com 2 CPUs compartilhadas e 2 GB, e para quando ocioso. A primeira visita após um período parado leva alguns segundos enquanto a máquina liga e carrega os modelos. Há cobrança conforme o uso.

## Modelos no volume

O manifesto de produção (`backend/config.json`) e o volume não usam os pacotes locais versionados em `backend/weights-local/`. Para mudar os modelos de produção, primeiro copie os novos pacotes para o volume e confira seus hashes antes de publicar um manifesto atualizado.

Os oito pacotes privados ficam em /data/weights/orfability-56-v3 no volume orf_weights montado em /data, fora da imagem. Publicar não exige os PKL no computador e nunca os apaga. O app confere o SHA-256 de cada arquivo ao iniciar e não sobe se algum faltar ou mudar. scripts/deploy_fly.py recusa publicar em um app sem esse volume.

Os sete pacotes All_*_pkls.pkl.gz contêm os PKL originais comprimidos. All_Atha_pkls.zip contém os 11 PKL individuais. Preserve os PKL antigos em /data/weights e guarde cada nova versão em outra pasta. Para reverter, restaure a imagem anterior com o manifesto e o frontend correspondentes.

Para recriar o volume a partir de uma cópia local dos oito PKL (por exemplo, em backend/weights):

1. flyctl volumes create orf_weights -a orfability-1c5d6e54ad -r sjc -s 1
2. Com o volume livre, inicie uma máquina temporária: flyctl machine run python:3.13-slim -a orfability-1c5d6e54ad -r sjc --volume orf_weights:/data --name filler --entrypoint sleep -- infinity
3. Crie a pasta com flyctl ssh console -a orfability-1c5d6e54ad --machine ID -C "mkdir -p /data/weights/orfability-56-v3" e envie cada arquivo com flyctl ssh sftp put -a orfability-1c5d6e54ad --machine ID backend/weights/orfability-56-v3/ARQUIVO /data/weights/orfability-56-v3/ARQUIVO.
4. Confira com sha256sum /data/weights/orfability-56-v3/All_* contra config.json, destrua a máquina com flyctl machine destroy ID --force e publique.

A organização permite no máximo 3 máquinas.

## Publicar

Execute na raiz do repositório, com flyctl autenticado em uma conta da organização rogerio-margis:

~~~shell
flyctl auth login
python scripts/deploy_fly.py
curl https://orfability-1c5d6e54ad.fly.dev/health
~~~

Abra o site, carregue o exemplo e classifique. Em caso de erro, use flyctl logs -a orfability-1c5d6e54ad. Para reverter, publique novamente um commit anterior que já use o volume; o volume não muda. Commits mais antigos que esta mudança esperam os modelos dentro da imagem e não funcionam com o app atual.

## API

GET /health indica disponibilidade e o limite max_unique. A interface usa análises em segundo plano: POST /jobs?id=ID cria a análise, POST /jobs/ID/sequences?index=K envia cada parte (até 20.000 sequências), POST /jobs/ID/run inicia, GET /jobs/ID informa o progresso e GET /jobs/ID/votes?start=A&end=B devolve os votos. Cada pipeline aplica o pré-processamento ajustado no treinamento aos descritores brutos. POST /predict continua disponível para um array JSON de peptídeos em uma única requisição. Só uma análise roda por vez; outra recebe 409 ou 503. Requisições da própria página são sempre aceitas. Outras origens precisam estar em ALLOWED_ORIGINS; o padrão inclui localhost e o Surge.

[Documentação do Fly.io](https://fly.io/docs/flyctl/deploy/)
