# Backend no Fly.io

A configuração aponta para orfability-1c5d6e54ad em sjc, 2 CPUs compartilhadas e 2 GB. O serviço para quando ocioso e reinicia sob demanda. Há cobrança conforme o uso. A API escuta em 7860 no contêiner. O servidor de desenvolvimento usa 8765.

1. Instale flyctl, autentique-se e confirme a conta e a aplicação. Execute os comandos na raiz do repositório. Para uma aplicação diferente ajuste backend/fly.toml e frontend/app.js antes de publicar.
2. No bloco [env] de backend/fly.toml, defina ALLOWED_ORIGINS conforme o exemplo abaixo, substituindo o domínio da Vercel pelo real. Mantenha o Surge enquanto ele estiver em uso. Não use espaços entre origens. O CORS limita navegadores, mas não autentica clientes. Considere autenticação e cotas para limitar gastos.
3. Defina ORF_MODELS na sessão local ou coloque os oito PKL confiáveis em backend/weights. O script copia apenas o código necessário e os modelos com hash conferido. A compilação remota envia esses arquivos ao Fly.io e os inclui na imagem privada. Não publique a imagem ou os pesos em repositórios públicos.

~~~toml
[env]
  ALLOWED_ORIGINS = "https://orfability-classifier.surge.sh,https://SEU-DOMINIO.vercel.app"
~~~

~~~powershell
flyctl auth login
flyctl status -a orfability-1c5d6e54ad
$env:ORF_MODELS = "D:\Modelos\PKLs"
python scripts/deploy_fly.py
Invoke-RestMethod https://orfability-1c5d6e54ad.fly.dev/health
~~~

4. Verifique ready e rode o exemplo pela interface. Se necessário confira flyctl logs -a orfability-1c5d6e54ad. Para reverter, restaure a imagem anterior verificada pelo histórico de releases ou republique a revisão anterior com os mesmos modelos.
5. GET /health indica disponibilidade. POST /predict recebe um array JSON de peptídeos. O retorno traz os votos por espécie e a versão da normalização. Um pedido simultâneo pode receber 503. O endpoint raiz serve o estado da API. A página deve ser acessada pelo Surge ou pela Vercel após este deploy.

[Documentação do Fly.io](https://fly.io/docs/flyctl/deploy/)
