# Newsletter de Thyfani Xavier

Esta pasta começa com `_`, então o GitHub Pages não a coloca no site. Se o repositório for público, ela ainda pode ser lida no GitHub. Não guarde aqui lista de contatos nem chaves.

- `modelo.html`: base para as próximas edições
- `edicao-01.html`: primeira edição de exemplo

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

Thyfani escolheu o Brevo em 30/12/2026. A conta e um primeiro formulário existem. O endereço do formulário já está no site, mas o cadastro segue desativado: falta ligar a confirmação dupla, que o Brevo só libera depois de confirmar o telefone no perfil.

É gratuito para começar, tem opção em português, cobra em real se um dia precisar do plano pago e guarda bem mais contatos que o MailerLite. O limite é de 300 e-mails por dia: acima disso, a edição precisa ser reenviada no dia seguinte para o restante. A marca do Brevo aparece no rodapé. Para tirá-la, o plano Standard custa R$ 81 por mês.

- **Formulário:** no site, com o visual atual.
- **Lista de contatos:** na conta de Thyfani no Brevo.
- **Confirmação, envio e descadastro:** no Brevo.
- **Modelos:** nesta pasta, para copiar e colar no Brevo.

### Conferir ao criar a conta

- Se o editor de HTML está liberado no plano grátis. A ajuda descreve o editor, mas não diz em quais planos.
- Se o formulário em HTML simples funciona com a confirmação por e-mail. Esse formato não aceita a proteção contra robôs do Brevo.
- O endereço de resposta. `thyfani.com.br` ainda não tem caixa de e-mail; dá para enviar com ele, mas as respostas precisam ir para outro endereço, como o Gmail.

## LGPD

O consentimento precisa ser livre, informado e fácil de retirar, e quem guarda os dados precisa conseguir provar que ele foi dado ([Lei 13.709, art. 8º](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)). Por isso a caixa começa desmarcada, a finalidade está escrita ao lado dela e o cadastro deve usar confirmação por e-mail. Os contatos da prospecção não se cadastraram e não entram na lista.

## Para ligar o cadastro

1. Thyfani confirma o telefone no perfil do Brevo. Depois, nas Configurações do formulário, marcar “E-mail duplo de confirmação”.
2. Conferir se o endereço em `action` e os campos `NOME`, `EMAIL` e `OPT_IN` de `index.html` continuam iguais aos do Brevo. O navegador segue para a página do serviço, que mostra o resultado real.
3. Tirar o `disabled` do `fieldset` e o aviso “As inscrições ainda não abriram”.
4. Em `newsletter/index.html`, tirar o aviso de que as inscrições não abriram.
5. Autenticar o domínio no DNS e testar com um e-mail próprio: cadastro, confirmação, recebimento e saída.

## Para montar uma edição

1. Copie `modelo.html` e troque o assunto (`<title>`), a frase de prévia, o título e o texto.
2. Não apague `{{ unsubscribe }}` nem `{{ mirror }}`: o Brevo troca esses códigos pelos links de saída e de leitura no navegador.
3. Cole no editor de HTML e mande um teste para você. Abra no Gmail do computador e do celular.

A imagem do topo só aparece depois que `assets/newsletter-topo.png` estiver no site. O Gmail costuma trocar as fontes do site por Arial; por isso o nome no topo é uma imagem.

## Frequência e primeiros temas

Uma edição por mês, por exemplo na segunda terça-feira. Reserve uma ou duas horas em um fim de semana para escrever e meia hora para revisar e agendar. Depois de quatro edições, dá para decidir se cabe passar para duas por mês. Nesse caso, mude o “Uma vez por mês” do site.

1. Como pedir uma fórmula para a IA e receber a certa (pronta de exemplo).
2. Como arrumar uma planilha bagunçada antes de fazer um painel: datas, nomes repetidos e colunas misturadas.
3. O que não colar em uma ferramenta de IA e como trocar dados reais por exemplos.
4. Uma tarefa repetida que vale automatizar: como escolher, medir o tempo gasto e testar em pequena escala.
