# ORFability Classifier

Interface estática e API Python para classificar FASTA de peptídeos ou ORFs completas com 11 modelos por espécie. A regra por espécie é 6/11, Majority exige 5/8 e Strict exige 8/8. Cada pipeline transforma os 56 descritores brutos conforme o treinamento. Outros peptídeos da entrada não alteram a escala. A interface envia o conjunto ao servidor em partes e acompanha a análise em segundo plano, sem limite de tempo por requisição. O servidor aceita até 1.000.000 de sequências únicas por análise (ORF_MAX_UNIQUE).

## Organização

- `frontend/`: HTML, CSS, JavaScript e imagens institucionais.
- `backend/`: aplicação WSGI, cálculo dos descritores e configuração do Fly.io.
- `backend/weights-local/`: os oito pacotes `.pkl.gz` para uso local e o manifesto SHA-256 correspondente.
- `scripts/`: servidores de desenvolvimento e publicação no Fly.io.
- `tests/`: testes e votos de referência do treinamento local.

## Desenvolvimento local (Windows, macOS e Linux)

Requer Python 3.13. Na raiz do projeto, execute:

```sh
python3.13 scripts/dev.py  # Windows: py -3.13 scripts/dev.py ou IniciarLocal.cmd
```

Abra [a interface](http://127.0.0.1:3000). A API local responde em [127.0.0.1:8765/health](http://127.0.0.1:8765/health). Encerre com Ctrl+C.

Na primeira execução o script cria `.venv` e instala as dependências (requer internet). Ele prepara scikit-learn 1.10.0 e XGBoost 3.5.0 para os oito modelos locais. Use `--setup` para apenas preparar o ambiente. Depois da instalação, a análise local funciona offline e não exige variáveis de ambiente. O app verifica os hashes dos pacotes antes de carregá-los. Use apenas pickles de procedência confiável.

Para usar outro conjunto de modelos, defina `ORF_MODELS` com a pasta dos pacotes e `ORF_CONFIG` com o caminho do respectivo manifesto. Os caminhos `name` são relativos a `ORF_MODELS` e cada campo `sha` deve corresponder ao arquivo de pesos. `ORF_RUNTIME_110` pode indicar um ambiente de modelos já preparado.

A versão `orfability-56-v3` mantém `shannon_entropy_bits` e exclui `shannon_entropy_normalized`. Não aplique Min–Max ao lote: os pipelines salvos aplicam limites fixos, RobustScaler, StandardScaler ou log1p seguido de RobustScaler, conforme o descritor.

## Verificação

Execute `python3.13 scripts/dev.py --test` para iniciar os dois serviços em portas temporárias, testar o HTTP e encerrá-los. Com os serviços já ativos, use `python3.13 tests/smoke.py`. O teste `tests/validate56.py` compara os modelos às exportações de treinamento e deve usar scikit-learn 1.10.0 para os pacotes locais.

## Produção

Um único app no Fly.io serve a interface e a API em https://orfability-1c5d6e54ad.fly.dev. O Fly usa seus próprios pesos e o manifesto `backend/config.json`; os pesos locais versionados não são enviados para a imagem nem substituem os pesos do volume. Consulte [Fly.io](docs/fly.md). O site no Surge continua funcionando até ser desativado. Um frontend na [Vercel](docs/vercel.md) só funciona se a origem dele for adicionada a `ALLOWED_ORIGINS`.
