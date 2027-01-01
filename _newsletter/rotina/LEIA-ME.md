# Rotina da newsletter diária

Busca notícias em feeds, resume com uma IA paga por uso, confere tudo por código e monta a edição no visual de jornal. Roda no GitHub. Roda todo dia às 7h17 e só envia depois que Thyfani aprova.

## Quem chama todo dia

Dois relógios, que não se atrapalham, porque cada um só chama se a newsletter ainda não rodou no dia:

- **O Mac** (`mac/`): às 7h17, com reservas até 11h47. Se o Mac estiver dormindo, chama quando ele acordar; se estiver desligado, quando alguém entrar na conta. O registro fica em `~/Library/Logs/newsletter.log`.
- **O GitHub** (`.github/workflows/newsletter-horario.yml`): às 7h23, com três reservas. Nos dois primeiros dias não disparou nenhuma vez.

Para desligar o do Mac: `launchctl bootout gui/$(id -u)/com.thyfanixs.newsletter` e apague `~/Library/LaunchAgents/com.thyfanixs.newsletter.plist`.

## O que acontece em cada rodada

1. **Coleta** (`coleta.py`): lê os feeds de `fontes.json` e guarda o que saiu nas últimas 48 horas. Lançamentos de modelos de IA e inovações valem por 72 horas, e os modelos têm prioridade na escolha. Tira propaganda, rumores, repetidas e o que já saiu em outro dia, mesmo com outro título ou em outro site: a rotina lembra dos títulos e das frases dos últimos sete dias. O que não pode voltar nunca fica em `ja_saiu.json`.
2. **Escolha:** a IA dá nota de 0 a 3 para cada título. Só passa quem tira 2 ou 3.
3. **Texto** (`ia.py`): a IA lê uma notícia por vez, anota os fatos e escreve a partir das anotações. Não dá conselho nem opinião.
4. **Conferência** (`verificacao.py`): descrita abaixo. Cada notícia tem quatro chances. Se falhar em todas, a notícia sai da edição. Em dia fraco, com menos de quatro aprovadas, as recusadas passam por mais uma rodada, com a mesma conferência.
5. **Montagem** (`montagem.py`): preenche `modelo.html`.
6. **Rascunho e aviso** (`brevo.py`): cria o rascunho no Brevo e manda a edição só para Thyfani.
7. **Aprovação e envio** (`aprovacao.py` e `brevo.py`): conforme o modo.

Cada edição leva de quatro a seis notícias. Se faltarem notícias de IA, até duas de inovação completam a edição, sempre depois delas. Com menos de quatro aprovadas, nada é enviado e Thyfani recebe um aviso.

## Como a rotina evita invenção

Link, nome da fonte e data são copiados do feed. A IA não escreve nenhum deles. O título também é copiado quando a fonte é em português.

Nas fontes em inglês, a IA traduz título e texto, e o código recusa a tradução com número ou nome que não está no original. Depois de escrita, cada frase precisa de duas provas: uma na tradução e outra no texto em inglês. As duas vão no e-mail de aprovação. Outras línguas ficam de fora porque o código não consegue conferir números e nomes nelas.

Depois da manchete há uma faixa com dois **quadros**: uma dica de IA todo dia e, alternando, "O que é" ou "Curiosidade". `quadros.py` escolhe o tema em `temas.json`: páginas de ajuda oficiais, um guia de pedidos e verbetes da Wikipédia. A lista de ajuda do Gemini é lida do site, então páginas novas entram sozinhas. A IA escreve só com o texto da página, e cada frase, inclusive o título, precisa de prova. Um tema só volta depois que todos os outros do mesmo tipo saíram. Se nada passar, a edição sai sem o quadro. Para acrescentar temas, ponha o nome do verbete ou a página em `temas.json`. Para ler uma amostra antes: `rotina.py --so-quadros 6`.

O assunto **Jeitos de usar** traz no máximo um relato por edição sobre formas novas de usar IA (Obsidian, especificação, hooks, skills), de até sete dias atrás. As fontes dele têm `"uso": true` em `fontes.json`.

A IA trabalha em duas etapas: primeiro lê a notícia e anota os fatos; depois escreve só com o título e as anotações, sem ver a notícia. Assim o texto não fica colado no original.

O código recusa o texto quando:

- um número, uma medida, um mês, um dia da semana ou uma quantidade como "metade" não está na fonte. "5 milhões" não vira "5 bilhões", nem "dias" vira "anos";
- um nome próprio não está na fonte, ou um nome e um sobrenome não aparecem juntos nela;
- algo entre aspas não está na fonte com as mesmas palavras;
- uma data aparece na fonte só em uma frase sobre outro fato, como a data de publicação de um material;
- há link, código, 12 palavras seguidas copiadas, frase sobre "o texto" em vez do fato, tamanho errado ou texto fora do português.

Depois, uma segunda chamada à IA aponta, para cada frase, o trecho da notícia que serve de prova. Quem decide é o código: o trecho precisa existir na fonte e conter os números da frase. Se a fonte diz "segundo fulano" ou "não", a frase precisa manter isso. Toda frase precisa de prova. Se só a prova estiver errada, a rotina pede a prova outra vez, sem mexer no texto.

Quando uma frase é reprovada, o código tira só ela, desde que a abertura fique, sobrem pelo menos três frases, nenhum nome fique sem apresentação e a frase retirada não traga uma ressalva ou negação. Fora disso, o texto inteiro é refeito ou a notícia sai.

No fim, a edição pronta é comparada outra vez com os itens do feed, e a página só pode ter os links do modelo e os das notícias. As imagens também: só entram as do modelo e as ilustrações próprias.

**Isso reduz muito o risco, mas não garante erro zero.** Ainda podem passar:

- erro que já veio da fonte;
- palavras certas ligadas de um jeito errado, como trocar a ordem de dois acontecimentos;
- detalhe importante que ficou de fora.

O texto dos feeds é tratado como material de leitura. A IA não abre páginas nem tem acesso ao Brevo, então uma ordem escondida em uma notícia só alcançaria o texto daquela notícia.

## Ilustrações

A manchete leva um desenho próprio, escolhido por código pelo assunto da notícia. Hoje existem dois: privacidade e um geral, que serve para todos os outros assuntos. As fotos dos sites de notícia não são usadas, porque têm direitos autorais. Com as imagens bloqueadas, aparece uma descrição no lugar.

Cada assunto tem dois desenhos, que se revezam quando ele volta à manchete. Os desenhos estão em `_newsletter/ilustracoes/desenho.html`. Para criar outro, acrescente o desenho ali, gere o PNG e inclua o assunto em `ILUSTRACOES`, em `montagem.py`:

```bash
python3 _newsletter/ilustracoes/gerar.py privacidade geral
```

## Os dois modos

O modo fica em uma linha só, em `envio.json`. Só Thyfani muda.

- `"rascunho"` (padrão): a edição espera a aprovação.
- `"automatico"` (desligado): a edição que passar em tudo é enviada. Uma palavra escrita errada para a rotina, sem enviar.

### Aprovar pelo celular

1. Chega um e-mail com o jornal pronto, o botão "Aprovar ou recusar" e, no fim, cada frase ao lado do trecho da fonte.
2. O botão abre a rodada no GitHub. Toque em **Review deployments**, marque `newsletter-aprovar` e escolha **Approve and deploy** ou **Reject**.
3. Sem erro, aprove sem comentário. Com erro, escreva qual foi no comentário e recuse; ou corrija o rascunho no Brevo e depois aprove.

A edição sem resposta é cancelada quando a do dia seguinte começa. O envio também confere se a aprovação veio da conta dona do repositório, se é a edição do dia, se ainda é rascunho, se a lista é a certa e se ela tem até 280 pessoas.

O endereço da página de aprovação funciona no navegador do celular. A documentação não diz se o aplicativo do GitHub mostra esse botão.

### Registro de erros e quando ligar o automático

O registro é o histórico do GitHub: cada resposta guarda data, decisão e comentário. `aprovacao.py` lê esse histórico e conta as edições seguidas sem correção. O número aparece no e-mail de cada dia. Os comentários são públicos.

**Critério proposto:** 30 edições seguidas aprovadas sem nenhuma correção de fato, número, nome, data ou sentido. Um erro volta a contagem para zero. Trocar a IA, as regras de texto ou a conferência também: atualize `contar_desde` em `envio.json`.

Trinta edições sem erro ainda são compatíveis com um erro a cada dez edições; sessenta, com um a cada vinte. É uma conta de estatística, não uma previsão. E só vale se a leitura for feita de verdade todos os dias. Depois de ligar, um erro percebido é motivo para voltar ao modo rascunho.

## A IA: DeepSeek

Escolha de Thyfani em 30/12/2026. O modelo é o `deepseek-flash`, o mais barato da empresa. Só vai para lá o texto público das notícias, nunca dados de inscritos.

| Gasto fora do horário de pico | Por edição | Por mês | R$ 10 duram |
|---|---|---|---|
| Dia comum | R$ 0,04 | R$ 1,25 | 8 meses |
| Dia comum, com folga | R$ 0,06 | R$ 1,75 | quase 6 meses |
| Todo dia no limite máximo | R$ 0,77 | R$ 23 | 13 dias |

A conta já inclui a segunda chamada, que confere o texto. O dia comum tem 7 textos, com cerca de 28 mil tokens de leitura e 5 mil de escrita; a folga usa 40 mil e 7 mil. O limite máximo supõe que tudo falhe em todas as tentativas, com respostas no maior tamanho; é improvável. O teste real de 30/12 custou US$ 0,0044, cerca de R$ 0,03, antes dos ajustes que deixam o texto maior. O tamanho das notícias foi medido em caracteres e convertido pela regra do DeepSeek; o número exato só aparece com a chave, no relatório de cada rodada. Dólar a R$ 5,68, sem impostos nem taxa do cartão.

- **Horário:** de segunda a sexta o preço dobra das 22h à 1h e das 3h às 7h, no horário de Brasília. Por isso o horário previsto é 7h17, que continua barato mesmo se o GitHub atrasar.
- **Preço por milhão de tokens:** US$ 0,15 para ler e US$ 0,60 para escrever, fora do pico.
- **Pagamento:** PayPal, cartão, Alipay ou WeChat Pay. Pix e boleto não aparecem. O saldo não vence. A recarga mínima e a aceitação de cartões brasileiros não estão na ajuda; só dá para ver na página de recarga.
- **Dados:** ficam em servidores na China. A política permite usar dados para treinar os modelos e prevê o direito de recusar. Como só vai notícia pública, o risco é baixo. Os dados da conta, como e-mail e pagamento, seguem a mesma política.

**Se o crédito acabar ou o DeepSeek falhar,** a rotina para, nada é enviado e Thyfani recebe o aviso.

No primeiro teste real, o português do DeepSeek saiu correto e claro. A segunda chamada às vezes repetiu a frase em vez de copiar a prova.

Para trocar de fornecedor, mude a linha `"usar"` em `ia.json` e cadastre o segredo com o nome que está lá. OpenAI, Mistral e Google já estão preenchidos. No Google, a cota grátis vale no Brasil, mas o limite diário só aparece dentro da conta e o conteúdo enviado pode ser lido por revisores e usado para melhorar os produtos.

Fontes: [preços](https://api-docs.deepseek.com/quick_start/pricing), [recarga](https://static.deepseek.com/faq/index.html?lang=en#/question/top-up), [validade](https://static.deepseek.com/faq/index.html?lang=en#/question/balance-validity), [privacidade](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html), [erros](https://api-docs.deepseek.com/quick_start/error_codes).

### Criar a chave e guardar no GitHub

Esta parte é de Thyfani. A chave funciona como uma senha: não mande em conversa nem salve em arquivo.

1. Entre em [platform.deepseek.com](https://platform.deepseek.com) e crie a conta.
2. Abra **Top up** e coloque o menor valor que a página aceitar.
3. Abra **API keys**, crie uma chave com o nome `newsletter` e copie. Ela costuma aparecer uma vez só.
4. No GitHub, abra o repositório `meu-portfolio` e vá em **Settings > Secrets and variables > Actions**.
5. Toque em **New repository secret**. Em **Name**, escreva `DEEPSEEK_API_KEY`. Em **Secret**, cole a chave. Toque em **Add secret**.

Se a chave vazar, apague no DeepSeek e crie outra.

## Ligada desde 30/12/2026

Thyfani autorizou o horário das 7h17 no modo com aprovação. Quem chama é `.github/workflows/newsletter-horario.yml`: em 31/12 o GitHub pulou o horário, então há mais três, às 7h47, 8h47 e 9h47, que só valem se a newsletter ainda não rodou no dia. Os segredos `DEEPSEEK_API_KEY`, `BREVO_API_KEY`, `BREVO_LISTA_ID` e `AVISO_EMAIL` ficam em Settings > Secrets and variables > Actions. Nunca colar chave em conversa ou arquivo. O bloqueio de endereços desconhecidos do Brevo precisa continuar desligado, porque o endereço das máquinas do GitHub muda.

Para parar: no GitHub, em Actions > Horário da newsletter, abrir o menu de três pontos e escolher **Disable workflow**. Ou não aprovar: sem aprovação no mesmo dia, nada é enviado.

## GitHub

O repositório é público, então as máquinas são grátis e sem limite de minutos. O horário pode atrasar ou, raramente, falhar, e o agendamento é pausado após 60 dias sem atividade no repositório. O relatório e a edição ficam visíveis para quem abrir a rodada, mesmo antes da aprovação.

Os termos dizem que o Actions é para desenvolver e testar o software do repositório. Uma newsletter diária pode ser vista como outro uso. O risco parece pequeno, mas existe, e a punição prevista é perder o acesso às máquinas.

Fontes: [cobrança](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [agendamento](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), [aprovação](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments), [termos](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features).

## O que foi testado

- **Com resposta simulada, sem IA:** o caminho inteiro. Cinco notícias inventadas; a que trazia número e nome falsos saiu da edição, e a que perdeu o "segundo a consultoria" foi recusada e corrigida na segunda tentativa.
- **Com servidores de mentira:** formato do pedido às quatro IAs, falta de crédito no meio da edição, aprovação no GitHub, rascunho e envio no Brevo, sem sair desta máquina.
- **Com notícias reais:** a coleta. As regras de texto também aceitaram três resumos antigos, feitos por uma IA local; a segunda leitura não foi repetida neles.

- **Com o DeepSeek de verdade, no GitHub, em 30/12/2026:** 13 pedidos, 18.041 tokens lidos, 2.772 escritos, US$ 0,0044 e 19 segundos. De 8 textos, 6 foram recusados e só 2 notícias passaram; não houve edição. As regras foram ajustadas depois disso e ainda não rodaram com a IA real.

- **Ajustes de 30/12/2026, depois de ler três rodadas reais:** a data é comparada só com o pedaço da frase em que está, e o nome da empresa sozinho não vale como prova. A correção leva o trecho da fonte que contradiz a frase. Um fato não sai em duas notícias, cada empresa aparece no título de no máximo duas, e "e sim" só passa se a fonte disser o mesmo.

- **Fluxo completo, em 30/12/2026:** rascunho no Brevo, aviso, aprovação de Thyfani no GitHub e envio para dois e-mails próprios, com 2 de 2 entregues. O plano grátis do Brevo aceita campanhas pela API. No computador o visual ficou bom; no celular as letras claras apagaram. O modelo passou a protegê-las, e Thyfani confirmou no próprio celular que ficou bom.

No teste anterior, com IA local e regras mais fracas, passaram uma data errada, uma ordem de fatos trocada e duas análises de terceiros contadas como fato. As regras de hoje miram esses casos, mas só a fase de aprovação vai mostrar quanto resolvem.

## Rodar neste computador

```bash
python3 _newsletter/rotina/testes.py
```

```bash
python3 _newsletter/rotina/rotina.py --simular
```

```bash
python3 _newsletter/rotina/rotina.py --so-coletar
```

Para ver o e-mail de aprovação da simulação, sem enviar nada:

```bash
python3 _newsletter/rotina/brevo.py avisar --pasta _newsletter/rotina/saida/simulacao
```

Uma edição escrita à mão fica em `_newsletter/edicoes/AAAA-MM-DD.json`. Para montar o HTML:

```bash
python3 _newsletter/rotina/montagem.py _newsletter/edicoes/2026-12-30.json
```
