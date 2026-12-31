# Newsletter de Thyfani Xavier

Esta pasta começa com `_`, então o GitHub Pages não a coloca no site. Se o repositório for público, ela ainda pode ser lida no GitHub. Não guarde aqui lista de contatos nem chaves.

- `modelo.html`: base das edições, com visual de jornal e os quadradinhos do site
- `edicoes/`: edições prontas. A primeira real é `2026-12-30`, aprovada por Thyfani em 30/12/2026 e ainda não enviada
- `ilustracoes/`: desenhos próprios da manchete e o programa que gera os PNGs
- `rotina/`: protótipo que monta, confere e prepara o envio da edição do dia pelo GitHub. O horário está desligado e o envio só sai com aprovação. Veja `rotina/LEIA-ME.md`
- `edicao-01.html`: exemplo antigo, ainda no visual anterior

## Onde pode rodar

O site fica no GitHub Pages, que só entrega páginas prontas: não guarda cadastros nem envia e-mails. O formulário de contato usa o Formspree, que encaminha mensagens. O plano gratuito dele aceita 50 envios por mês e não serve para mandar newsletter nem cuidar de descadastro.

Consulta feita em 30/12/2026, nas páginas oficiais.

| | Brevo | MailerLite | Kit | Própria (Resend + programa) |
|---|---|---|---|---|
| Contatos no plano grátis | 100.000 | 250 | 10.000 (um trecho da página diz 1.000) | 1.000 |
| Envios no plano grátis | 300 por dia | 2.500 por mês | Sem limite informado | Página não deixa claro para newsletter |
| Primeiro plano pago | R$ 40/mês | US$ 12/mês | US$ 33/mês | US$ 40/mês para newsletter |
| Remetente com domínio próprio | Sim, com ajuste no DNS | Sim, com ajuste no DNS | Aceita; plano grátis não confirmado | Sim, com ajuste no DNS |
| Confirmação de cadastro | Sim | Sim | Sim | Precisa programar |
| Sair da lista | Automático | Automático | Automático | O serviço cuida |
| Visual do e-mail | Aceita HTML; marca do Brevo no rodapé | Aceita HTML; marca do MailerLite | Aceita HTML; marca do Kit | Livre |
| Uso sem programar | Sim, com opção em português | Sim; ajuda cita painel em inglês, espanhol e polonês | Sim; português não confirmado | Não |
| Dados | Bancos na União Europeia; alguns fornecedores nos EUA | Conferir no contrato | Conferir no contrato | Conferir no contrato |

Fontes: [Brevo, planos](https://www.brevo.com/pt/precos/todas-as-funcionalidades/), [Brevo, limites do grátis](https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan), [Brevo, formulário](https://help.brevo.com/hc/en-us/articles/208771869-Create-a-sign-up-form-in-Brevo), [Brevo, remetente](https://help.brevo.com/hc/en-us/articles/208836149-Create-a-new-sender-From-name-and-From-email), [Brevo, descadastro](https://help.brevo.com/hc/en-us/articles/209553645-Insert-a-custom-unsubscribe-link-in-your-emails), [Brevo, local dos dados](https://help.brevo.com/hc/en-us/articles/360001005510-Data-storage-location), [MailerLite, planos](https://www.mailerlite.com/pricing), [MailerLite, idioma](https://www.mailerlite.com/help/how-to-change-your-account-language-settings), [MailerLite, formulário](https://www.mailerlite.com/help/how-to-create-an-embedded-form), [Kit, planos](https://kit.com/pricing), [Kit, confirmação](https://help.kit.com/en/articles/2971364-the-all-important-double-opt-in), [Resend, planos](https://resend.com/pricing), [Resend, descadastro](https://resend.com/docs/dashboard/contacts/managing-unsubscribe-list), [Formspree, planos](https://formspree.io/plans).

## Serviço escolhido: Brevo

Thyfani escolheu o Brevo em 30/12/2026. O formulário pede nome, e-mail e autorização, com confirmação dupla ligada. O cadastro está pronto na branch; falta publicar e testar com um e-mail próprio.

É gratuito para começar, tem opção em português, cobra em real se um dia precisar do plano pago e guarda bem mais contatos que o MailerLite. O limite é de 300 e-mails por dia: acima disso, a edição precisa ser reenviada no dia seguinte para o restante. A marca do Brevo aparece no rodapé. Para tirá-la, o plano Standard custa R$ 81 por mês.

- **Formulário:** no site, com o visual atual.
- **Lista de contatos:** na conta de Thyfani no Brevo.
- **Confirmação, envio e descadastro:** no Brevo.
- **Modelos:** nesta pasta, para copiar e colar no Brevo.

### Conferir ao criar a conta

- Se o editor de HTML está liberado no plano grátis. A ajuda descreve o editor, mas não diz em quais planos.
- O endereço de resposta. `thyfani.com.br` ainda não tem caixa de e-mail; dá para enviar com ele, mas as respostas precisam ir para outro endereço, como o Gmail.

## LGPD

O consentimento precisa ser livre, informado e fácil de retirar, e quem guarda os dados precisa conseguir provar que ele foi dado ([Lei 13.709, art. 8º](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)). Por isso a caixa começa desmarcada, a finalidade está escrita ao lado dela e o cadastro deve usar confirmação por e-mail. Os contatos da prospecção não se cadastraram e não entram na lista.

## Como o cadastro funciona

1. A pessoa preenche o formulário do site, e `assets/site.js` envia os campos `NOME`, `EMAIL` e `OPT_IN` ao Brevo.
2. O Brevo manda um e-mail com um link. Só entra na lista quem clicar nele.
3. Se o formulário do Brevo for trocado, atualize o endereço em `action` e os nomes dos campos em `index.html`.

Falta autenticar o domínio no DNS e testar com um e-mail próprio: cadastro, confirmação, recebimento e saída.

## Para montar uma edição

1. Copie um arquivo de `edicoes/`, como `2026-12-30.json`, e troque os textos, os links e a data. A primeira notícia é a manchete.
2. Rode `python3 _newsletter/rotina/montagem.py _newsletter/edicoes/AAAA-MM-DD.json`. Ele cria o HTML para o Brevo e uma prévia para olhar no computador.
3. Não apague `{{ unsubscribe }}` nem `{{ mirror }}`: o Brevo troca esses códigos pelos links de saída e de leitura no navegador.
4. Cole no editor de HTML e mande um teste para você. Abra no Gmail do computador e do celular.

O nome no topo e os quadradinhos são as imagens `newsletter-jornal.png` e `newsletter-quadradinhos.png`, em `assets/`. Elas só aparecem no e-mail depois de publicadas no site. O Gmail costuma trocar as fontes do site por outras; por isso o nome é uma imagem e o texto usa Georgia, que já vem na maioria dos aparelhos.

O remetente só envia e não recebe. Não peça para a pessoa responder o e-mail.

## Frequência e primeiros temas

Thyfani escolheu uma edição por dia, com o que é preciso saber sobre inteligência artificial e novidades do mercado. No plano grátis do Brevo são 300 e-mails por dia, somando edições e confirmações de cadastro. Perto desse número de inscritos, será preciso mudar de plano.

Os temas abaixo servem para dias sem novidade importante.

1. Como pedir uma fórmula para a IA e receber a certa (pronta de exemplo).
2. Como arrumar uma planilha bagunçada antes de fazer um painel: datas, nomes repetidos e colunas misturadas.
3. O que não colar em uma ferramenta de IA e como trocar dados reais por exemplos.
4. Uma tarefa repetida que vale automatizar: como escolher, medir o tempo gasto e testar em pequena escala.
