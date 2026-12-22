# Frontend na Vercel

1. Importe o repositório privado pelo painel da Vercel e autorize acesso apenas a esse projeto. Selecione main como branch de produção.
2. Escolha frontend como Root Directory e Other como Framework Preset. Deixe a compilação desativada e use a própria raiz selecionada para servir index.html. Não instale dependências. Nenhum PKL ou segredo deve ir para a Vercel.
3. Publique e copie a origem HTTPS estável, sem barra final. Adicione-a ao ALLOWED_ORIGINS no [backend](fly.md). As URLs temporárias de preview são origens diferentes.
4. Confirme se apiBase em frontend/app.js aponta para a aplicação Fly correta. Recarregue o site, escolha Peptides, Load example e Classify sequences. Confira cinco linhas e as oito espécies. Verifique a exportação CSV.
5. Commits em main podem disparar publicações pela integração Git. Para reverter use o último deployment funcional no painel.

As sequências peptídicas são enviadas ao Fly.io. Os cabeçalhos ficam no navegador. Não use dados confidenciais no site público.

[Documentação da Vercel](https://vercel.com/docs/builds/configure-a-build)
