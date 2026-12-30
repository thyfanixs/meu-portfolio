# thyfani.com.br

Portfólio pessoal de Thyfani Xavier, organizado como site estático de página única.

## Estrutura

- `index.html`: o site inteiro (abertura, sobre, currículo, workshops, projetos, artigos e contato)
- `sobre.html`, `curriculo.html`, `projetos.html`, `laboratorio.html`, `artigos.html`, `contato.html`: redirecionam links antigos para a seção certa
- `assets/styles.css`: estilos
- `assets/site.js`: seção ativa no menu e contagem de visitas
- `newsletter/index.html`: como sair da newsletter e como os dados são usados
- `_newsletter/`: modelo de e-mail, edições e guia da newsletter (a pasta começa com `_`, então não vai para o site)
- `CNAME`: domínio customizado para GitHub Pages

Ao mudar `styles.css` ou `site.js`, troque o `?v=` deles em `index.html`, para o navegador não usar a versão antiga guardada.
