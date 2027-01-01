# thyfani.com.br

Portfólio pessoal de Thyfani Xavier, organizado como site estático.

## Estrutura

- `index.html`: a página principal (abertura, sobre, projetos, artigos e contato)
- `curriculo.html`: currículo completo
- `workshops/index.html`: níveis, preços e práticas dos workshops; os links antigos `/#workshops`, `/#inscricao` e `/#perguntas` vêm para cá
- `perguntas.html`: perguntas frequentes sobre os workshops
- `inscricao.html`: inscrição nos workshops; `?nivel=` já escolhe o nível
- `sobre.html`, `projetos.html`, `laboratorio.html`, `artigos.html`, `contato.html`: redirecionam links antigos para a seção certa
- `assets/styles.css`: estilos
- `assets/site.js`: seção ativa no menu, demonstrações do Finly e do Conta Comigo, formulários e contagem de visitas
- `assets/projetos/`: imagens dos projetos em destaque
- `newsletter/index.html`: como sair da newsletter e como os dados são usados
- `_newsletter/`: modelo de e-mail, edições e guia da newsletter (a pasta começa com `_`, então não vai para o site)
- `CNAME`: domínio customizado para GitHub Pages

Ao mudar `styles.css` ou `site.js`, troque o `?v=` deles em todas as páginas que os usam, para o navegador não usar a versão antiga guardada.
