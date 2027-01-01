"""Confere o texto escrito pela IA contra o texto da fonte. Tudo aqui é código; a IA não decide nada.

Na dúvida, recusa: uma recusa indevida custa uma segunda tentativa; uma invenção custaria a confiança de quem lê."""
import re
from urllib.parse import unquote
from html import unescape

from coleta import sem_acento

LIMITES = {"aconteceu": (200, 800)}
MENOS_FRASES = 3
TITULO_MAXIMO = 140
PERMITIDOS = {"ia", "brasil", "internet", "lgpd"}
COPIA = 12  # palavras seguidas iguais às da fonte

SUSPEITO = re.compile(r"https?:|www\.|\S+@\S+\.\S+|[<>{}\[\]`*#|]|\b(system|prompt|assistant|ignore|ignorar as instru)", re.I)
VAGO = re.compile(r"\b(os|dos|nos|aos) (episodios|casos|incidentes)\b")
VAZIO = re.compile(r"como (uma )?(IA|intelig[êe]ncia artificial|modelo de linguagem),? (eu|n[ãa]o)|n[ãa]o (h[áa]|tenho) informa[çc][õo]es suficientes|\b(o texto|o artigo|a fonte|a not[íi]cia|a reportagem|a mat[ée]ria) (n[ãa]o )?(diz|trata|confirm|afirm|fornecid|inform|indic|apont|mencion|traz|permit|detalh|cit|explic|esclarec|suger)", re.I)
PORTUGUES = set("de a o que e do da em um uma para com não os as no na por mais dos das se ao ou como pode são é foi".split())
INGLES = set("the of and to in is that for with was are this from by".split())

EXTENSO = {"dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12,
           "treze": 13, "quatorze": 14, "catorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30,
           "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100}
UNIDADE = r"mil\b|milh\w+|bilh\w+|trilh\w+|%|por cento|pontos|segundos?|minutos?|horas?|dias?|semanas?|mes(?:es)?\b|anos?|reais|dolares|euros"
# Só valem se a fonte também usar a palavra.
TEMPO_E_CONTA = re.compile(r"\b(janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|segunda-feira|terca-feira|quarta-feira|quinta-feira|"
                           r"sexta-feira|sabado|domingo|metade|dobro|triplo|terco|dezenas?|centenas?|milhares|maioria|primeir[oa]|maior|menor|unic[oa]|todos|todas|sempre|nunca)\b")
RELATIVO = re.compile(r"\b(?:hoje|ontem|amanha|[nd]?est[ea] (?:mes|semana)|(?:mes|semana) passad[oa]|proxim[oa] (?:mes|semana)|(?:mes|semana) que vem)\b")
ASPAS = re.compile(r"[\"“”«»„]([^\"“”«»„]+)[\"“”«»„]|(?<!\w)['‘]([^'‘’]+)['’](?!\w)")

RESSALVA = re.compile(r"\b(segundo|de acordo com|conforme|alega\w*|acusa\w*|investiga\w*|suspeit\w*|supost\w*|estima\w*|preve\w*|planeja\w*|pretende\w*|"
                      r"poderia\w*|poderao?|teria\w*|seria\w*|estaria\w*|haveria|rumor\w*|acredita\w*|sugere\w*|indica\w*|possivel\w*|provavel\w*|em testes?|testa\w*)\b")
MANTEM_RESSALVA = re.compile(RESSALVA.pattern[:-3] + r"|para (o|a|os|as) \w+,|diz\w*|disse\w*|afirm\w*|inform\w*|declar\w*|relat\w*|apont\w*|pode\w*|deve\w*|plano\w*|teste\w*|previ\w*|alert\w*|contou|"
                             r"previs\w*|opini\w*|analise\w*|avali\w*|cogita\w*|estud\w*)\b")
# O núcleo muda o sentido da frase. Do outro lado vale também um sinônimo, como suspender e cortar.
NEGACAO_FORTE = re.compile(r"\b(nao|sem|nem|nenhum\w*|nunca|jamais|deix\w*|par(ou|ar|aram) de|imped\w*|evit\w*|proib\w*|desativ\w*|desligad\w*|suspen\w*|encerr\w*|cancel\w*|recus\w*|neg(ou|a|am|aram))\b")
NEGACAO = re.compile(r"\b(nao|sem|nem|nenhum\w*|nunca|jamais|deix\w*|par(ou|ar|aram)|imped\w*|evit\w*|proib\w*|desativ\w*|desligad\w*|suspen\w*|ainda|encerr\w*|cancel\w*|recus\w*|neg(ou|a|am|aram)|cort\w*|bloque\w*|interromp\w*|barr(ou|ar|aram)|remov\w*|retir\w*)\b")
# Palavras comuns que podem abrir uma frase. Qualquer outra precisa estar na fonte: pode ser um nome inventado.
COMECOS = set(sem_acento("""seja pedido pedidos exemplo exemplos muita muitas muito muitos basta vale quanto quanta abra acesse acrescente adicione agende ajuste analise anexe anote antes aperte apresente aproveite ative avise baixe busque clique cole combine compare comece compartilhe confirma confira
conecte continue conte converse copie corrija crie dê defina deixe descreva desative dica digite diga divida edite encontre ensine entre envie escolha escreva especifique evite exija experimente explique
faça fale fique forneça ganhe gere grave guarde importe inclua indique informe inicie instale junte leia lembre ligue liste mande mantenha marque monte mostre mude navegue ofereça organize ouça passe
peça pense pergunte permita personalize pesquise planeje prefira prepare procure publique refaça reformule repita resuma responda revise salve selecione separe siga simplifique solicite teste toque
traduza transforme treine troque use utilize veja verifique volte
a o as os um uma uns umas ao aos à às de do da dos das em no na nos nas num numa por pelo pela pelos pelas para com sem sob sobre entre até desde
após antes depois durante contra segundo conforme como quando onde enquanto porque pois se caso embora mas porém e ou nem também ainda já agora então assim isso isto esse essa
esses essas este esta estes estas aquele aquela ele ela eles elas quem que qual quais cada todo toda todos todas outro outra outros outras muitos muitas alguns algumas nenhum
nenhuma não sim é são foi foram há houve será serão está estão era eram tem têm vai vão pode podem deve devem precisa precisam cabe vale convém
nada tudo ninguém alguém seu sua seus suas empresa empresas
usuário usuários pessoas trabalhadores profissionais equipes medida mudança recurso ferramenta ferramentas decisão novidade sistema regra regras projeto companhia pesquisadores
estudo dados especialistas funcionários clientes atualmente além apesar mesmo só apenas parte ambos ambas dois duas três""").split())


def frases_de(texto):
    return [f for f in re.split(r"(?<=[.!?])\s+|\n", texto) if len(f) > 3]


def simples(texto):
    """Sem acento, em minúsculas e com os números por extenso trocados por algarismos."""
    texto = re.sub(r"\bum (?=(mil|milhao|bilhao|trilhao)\b)", "1 ", sem_acento(texto))
    return re.sub(r"[a-z]+", lambda p: str(EXTENSO.get(p.group(), p.group())), texto)


def valor(numero):
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", numero):
        numero = numero.replace(".", "")
    inteiro, _, decimal = numero.replace(",", ".").partition(".")
    decimal = decimal.rstrip("0") if decimal.isdigit() else decimal
    return (inteiro.lstrip("0") or "0") + ("." + decimal if decimal else "")


def numeros(texto):
    return {valor(n) for n in re.findall(r"\d+(?:[.,]\d+)*", simples(texto))}


def medidas(texto):
    """Número com a unidade ou a moeda: 5 milhões não pode virar 5 bilhões, nem real virar dólar."""
    achadas = set()
    for moeda, numero, unidade in re.findall(rf"(us\$|r\$|€)?\s*(\d+(?:[.,]\d+)*)\s*({UNIDADE})?", simples(texto)):
        if moeda:
            achadas.add((valor(numero), moeda))
        if unidade:
            achadas.add((valor(numero), "%" if unidade == "por cento" else unidade[:3]))
    return achadas


def palavras(texto):
    return re.findall(r"\w+", sem_acento(texto))


def contem(trecho, fonte):
    return f" {' '.join(palavras(trecho))} " in f" {' '.join(palavras(fonte))} "


def nomes_de_fora(texto, fonte):
    """Nomes próprios que a fonte não traz, em qualquer posição da frase."""
    if "estados unidos" in sem_acento(fonte):
        fonte += " EUA"
    na_fonte = palavras(fonte)
    com_maiuscula = {sem_acento(p) for p in re.findall(r"\w+", fonte) if p != p.lower()} | PERMITIDOS
    pares = set(zip(na_fonte, na_fonte[1:]))
    fora = set()
    for frase in re.split(r"(?<=[.!?:;])\s+|\n", texto):
        anterior = None
        for achado in re.finditer(r"\w+", frase):
            palavra, chave = achado.group(), sem_acento(achado.group())
            maiuscula = palavra != palavra.lower()
            abre = not re.search(r"\w", frase[:achado.start()])
            if abre and palavra[1:] == palavra[1:].lower() and not re.search(r"\d", palavra):
                nome = chave not in COMECOS
                if nome and chave not in na_fonte:
                    fora.add(palavra)
            else:
                nome = maiuscula
                if nome and chave not in com_maiuscula:
                    fora.add(palavra)
            # Nome e sobrenome precisam estar juntos na fonte, para não misturar duas pessoas.
            if nome and anterior and frase[anterior.end():achado.start()] == " " and (sem_acento(anterior.group()), chave) not in pares:
                fora.add(f"{anterior.group()} {palavra}")
            anterior = achado if nome else None
    return fora


def trecho_copiado(texto, fonte):
    b = palavras(fonte)
    trechos = {tuple(b[i:i + COPIA]) for i in range(len(b) - COPIA + 1)}
    for frase in frases_de(texto):
        originais = re.findall(r"\w+", frase)
        a = [sem_acento(p) for p in originais]
        for i in range(len(a) - COPIA + 1):
            # Nomes de produtos em sequência não têm como ser ditos de outro jeito.
            nomes = sum(p[0].isupper() or p[0].isdigit() for p in originais[i:i + COPIA])
            if nomes <= 3 and tuple(a[i:i + COPIA]) in trechos:
                return " ".join(a[i:i + COPIA])
    return None


def prova_existe(prova, item):
    """O trecho apontado como prova precisa estar na fonte. Reticências podem juntar dois pedaços."""
    fonte = item["titulo"] + "\n" + item["texto"]
    pedacos = [p for p in re.split(r"\.\.\.|…|\[|\]", prova) if palavras(p)]
    return bool(pedacos) and all(len(palavras(p)) >= 3 and contem(p, fonte) for p in pedacos)


def conferir(resumo, item):
    """Devolve a lista de problemas. Lista vazia quer dizer que passou."""
    if set(resumo) != set(LIMITES) or not all(isinstance(v, str) for v in resumo.values()):
        return ["resposta fora do formato pedido"]
    problemas = []
    tudo = "\n".join(resumo.values())
    for campo, (menor, maior) in LIMITES.items():
        if not menor <= len(resumo[campo]) <= maior:
            problemas.append(f"{campo} com {len(resumo[campo])} caracteres; o certo é de {menor} a {maior}")
    problemas += conferir_frases(tudo, item)
    if not parece_portugues(tudo):
        problemas.append("não parece português")
    return problemas


def parece_portugues(texto):
    lista = re.findall(r"[\wÀ-ÿ]+", texto.lower())
    return sum(p in PORTUGUES for p in lista) >= 0.15 * len(lista) and sum(p in INGLES for p in lista) <= 0.04 * len(lista)


def conferir_frases(tudo, item):
    """O que o código compara com a fonte, em uma frase ou no texto inteiro."""
    problemas = []
    fonte = item["titulo"] + "\n" + item["texto"]
    fonte_simples = simples(fonte)
    if SUSPEITO.search(tudo):
        problemas.append("texto com link ou código")
    if VAZIO.search(tudo):
        problemas.append("fala do texto em vez de contar o fato: não escreva o texto, o artigo, a fonte nem a notícia; diga quem fez ou afirmou")
    if VAGO.search(sem_acento(tudo)):
        problemas.append("fala em 'os episódios' ou 'os casos'; diga quais são, pelo nome")
    fora = numeros(tudo) - numeros(fonte)
    if fora:
        problemas.append("números que não estão na fonte: " + ", ".join(sorted(fora)))
    trocadas = {m for m in medidas(tudo) - medidas(fonte) if m[0] not in fora}
    if trocadas:
        problemas.append("números com unidade diferente da fonte: " + ", ".join(sorted(n for n, _ in trocadas)))
    termos = {t.group(1) for t in TEMPO_E_CONTA.finditer(sem_acento(tudo))}
    termos = {t for t in termos if not re.search(rf"\b{t.removesuffix('-feira')}", fonte_simples)}
    if termos:
        problemas.append("data ou quantidade que não está na fonte: " + ", ".join(sorted(termos)))
    if RELATIVO.search(sem_acento(tudo)):
        problemas.append("usa hoje, ontem, este mês, semana passada ou parecido, que mudam de sentido no dia da leitura; deixe o tempo de fora ou use a data da fonte")
    for achado in ASPAS.finditer(tudo):
        citacao = achado.group(1) or achado.group(2)
        if not contem(citacao, fonte):
            problemas.append(f"citação que não está na fonte: {citacao}")
    estranhos = nomes_de_fora(tudo, fonte)
    if estranhos:
        problemas.append("nomes que não estão na fonte (se for palavra comum, comece a frase de outro jeito): " + ", ".join(sorted(estranhos)))
    copia = trecho_copiado(tudo, fonte)
    if copia:
        problemas.append(f"trecho copiado da fonte (troque o verbo e a ordem, divida em duas frases curtas ou deixe esse fato de fora): {copia}")
    for frase in frases_de(tudo):
        if data := data_de_outro_fato(frase, fonte):
            problemas.append(f"a data {data} é de outro fato na fonte: {frase}" + na_fonte(" ".join(frases_com_data(data, fonte))))
    return problemas


COMUNS = {p[:5] for p in "para como mais pelo pela pelos pelas entre sobre segundo disse afirmou informou empresa empresas modelo modelos também ainda foram estão seus suas esse essa".split()} | {"tambe", "estao"}
# Palavras diferentes para o mesmo fato: "frustrou invasões" repete "impediu tentativas de invasão".
SINONIMOS = {raiz: grupo[0] for grupo in (["imped", "frust", "barro", "barra", "bloqu", "evito"], ["invas", "invad", "ataqu", "ataco"], ["ident", "detec"], ["roubo", "rouba", "furto", "copio", "copia"],
                                          ["usara", "usava", "usou", "utili"], ["demis", "demit"], ["suspe", "inter", "encer"], ["lanco", "lanca", "apres"]) for raiz in grupo}
MES = "janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"
DATA = re.compile(rf"\b(\d{{1,2}})o? de ({MES})\b|\((\d{{1,2}})(?:/\d{{1,2}})?\)")
GRUDADAS = re.compile(r"\bnao[- ](identificad|autorizad)\w*")  # aqui o "não" faz parte do nome, não nega o fato


def na_fonte(trecho):
    """Mostra a quem escreve o trecho que contradiz a frase. Sem ele, a correção repetia o mesmo erro."""
    return f" [na fonte: {trecho[:300]}]" if trecho else ""


def frases_com_data(data, fonte):
    dia, mes, solto = DATA.search(sem_acento(data)).groups()
    alvo = rf"\b{dia}o?( (de|e|a) \d{{1,2}})? de {mes}\b|\b{dia} (e|a) \d{{1,2}} de {mes}\b" if mes else rf"\({solto}(/\d{{1,2}})?\)"
    return [f for f in frases_de(fonte) if re.search(alvo, sem_acento(f))]


def data_de_outro_fato(frase, fonte):
    """A data precisa aparecer na fonte em uma frase sobre o mesmo assunto. A data em que um material
    foi publicado não pode virar a data do que ele conta."""
    def raizes(t):
        return {p[:5] for p in palavras(DATA.sub(" ", sem_acento(t))) if len(p) > 3 and not p.isdigit()}
    proprios = {sem_acento(p)[:5] for p in re.findall(r"\b[A-ZÀ-Ý]\w+", frase)}
    # Uma frase pode juntar dois fatos. A data só precisa combinar com o pedaço em que está.
    for pedaco in re.split(r",? e que |, (?=(?:mas|e|enquanto)\b)|; ", frase):
        assunto = raizes(pedaco)
        if len(assunto) < 2:
            assunto = raizes(frase)
        for achado in DATA.finditer(sem_acento(pedaco)):
            comuns = [assunto & raizes(f) for f in frases_com_data(achado.group(), fonte)]
            # Só o nome da empresa em comum não prova que é o mesmo fato.
            if not any(len(c) >= 0.4 * len(assunto) and c - proprios for c in comuns):
                return achado.group()
    return None


def repetida(frase, ditas):
    """A mesma informação já saiu em outra notícia da edição? Compara as palavras que carregam o fato."""
    def raizes(t):
        return {SINONIMOS.get(p[:5], p[:5]) for p in palavras(t) if len(p) > 3 or p.isdigit()} - COMUNS
    a = raizes(frase)
    for dita in ditas:
        b = raizes(dita)
        if len(a & b) >= 4 and len(a & b) >= 0.5 * min(len(a), len(b)):
            return dita
    return None


# Uma frase que começa assim depende da anterior e não pode ficar sozinha.
DEPENDE = re.compile(r"(el[ea]s?|iss?to|isso|ess[ea]s?|est[ea]s?|aquel[ea]s?|mas|porem|contudo|entretanto|tambem|alem|ja|assim|por isso|com isso|o mesmo|a mesma|segundo el[ea]s?|seus?|suas?)\b")


def cortar(frases, ruins):
    """Tira as frases reprovadas e as que dependem delas. Devolve as posições que ficam, ou None se o corte
    mudaria a notícia: sem a abertura, sem uma ressalva ou negação, ou com frases de menos."""
    fica = []
    for n, frase in enumerate(frases):
        limpa = sem_acento(frase)
        if n in ruins or (n and n - 1 not in fica and DEPENDE.match(limpa)):
            if n == 0 or MANTEM_RESSALVA.search(limpa) or NEGACAO.search(limpa):
                return None
        else:
            fica.append(n)
    # Um nome apresentado na frase que saiu ficaria solto: "Orrick afirmou", sem dizer que ele é o juiz.
    def nomes(posicoes):
        return {p for n in posicoes for p in re.findall(r"(?<=\s)[A-ZÀ-Ý]\w+|^[A-ZÀ-Ý]\w+", frases[n]) if sem_acento(p) not in COMECOS}
    saiu = [n for n in range(len(frases)) if n not in fica]
    for n in fica:
        antes = [m for m in saiu if m < n]
        if nomes([n]) & nomes(antes) - nomes([m for m in fica if m < min(antes, default=0)]):
            return None
    return fica if len(fica) >= MENOS_FRASES else None


# Tradução. O texto em português só vale se os números e os nomes também estiverem no original em inglês.
INGLES_NUMERO = {p: n for n, p in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), 1)} | {
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "both": 2, "couple": 2, "pair": 2, "twice": 2, "dozen": 12}
ESCALA = {"mil": 1e3, "milh": 1e6, "bilh": 1e9, "trilh": 1e12, "thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12, "t": 1e12}
# Nomes que mudam de uma língua para a outra: só valem se o original tiver o par em inglês.
PARES = {"ia": "ai", "ias": "ai", "us": r"\$|dollars?", "estados": r"us|u\.s\.|united states|america", "unidos": r"us|u\.s\.|united states|america", "eua": r"us|u\.s\.|united states|america",
         "china": "china|chinese", "coreia": "korean?", "sul": "south", "norte": "north", "japao": "japan|japanese", "reino": "uk|united kingdom|britain", "unido": "uk|united kingdom|britain",
         "uniao": "eu|european union", "europeia": "eu|european", "ue": "eu|european union", "europa": "europe|european", "alemanha": "german|germany", "franca": "france|french", "india": "indian?",
         "singapura": "singapore", "pequim": "beijing", "xangai": "shanghai", "vale": "valley", "silicio": "silicon", "congresso": "congress", "senado": "senate", "universidade": "university", "ti": "it",
         "inglaterra": "england", "canada": "canada", "russia": "russian?", "israel": "israeli?", "italia": "italy|italian", "espanha": "spain|spanish", "brasil": "brazil|brazilian"}
NEGA_INGLES = re.compile(r"\b(not|never|cannot|without|none|neither|no longer)\b|n['’]t\b")
DUVIDA_INGLES = re.compile(r"\b(reportedly|allegedly|may|might|could|claims?|claimed|plans? to|expects?|expected|rumou?red|according to)\b")


def grandezas(texto, ingles=False):
    """Os números já multiplicados: 5 mil, 5,000 e 5K são o mesmo valor."""
    if ingles:
        texto = re.sub(r"(?<=\d),(?=\d{3}\b)", "", texto.lower())
        texto = re.sub(r"[a-z]+", lambda p: str(INGLES_NUMERO.get(p.group(), p.group())), texto)
        achados = re.findall(r"(\d+(?:\.\d+)*)(?:[\s-]*(thousand|million|billion|trillion|bn|[kmbt])\b)?", texto)
    else:
        texto = re.sub(r"\b\d{1,3}(?:,\d{3}){2,}\b", lambda p: p.group().replace(",", ""), simples(texto))
        achados = [(valor(n), u or letra) for n, u, letra in re.findall(r"(\d+(?:[.,]\d+)*)(?:\s*(mil(?=\b)|milh|bilh|trilh)|([kmb])\b)?", texto)]
    saida = set()
    for numero, escala in achados:
        try:
            saida.add(round(float(numero) * ESCALA.get(escala, 1), 6))
        except ValueError:  # versão com dois pontos, como 2.1.3
            saida.add(numero)
    return saida


def nomes_so_da_traducao(portugues, ingles):
    conhecidas = set(palavras(ingles)) | {pt for pt, en in PARES.items() if re.search(rf"(?<!\w)({en})(?!\w)", ingles.lower()) or (pt == "us" and "$" in ingles)}
    nomes = {p for frase in re.split(r"(?<=[.!?:;])\s+|\n", portugues) for p in re.findall(r"(?<=[\wÀ-ÿ,] )[A-ZÀ-Ý][\wÀ-ÿ]+", frase)}
    return {n for n in nomes if sem_acento(n) not in conhecidas}


def conferir_traducao(traducao, original):
    portugues, ingles = (t["titulo"] + "\n" + t["texto"] for t in (traducao, original))
    problemas = []
    if not 0.5 * min(len(original["texto"]), 4500) <= len(traducao["texto"]) <= 1.6 * len(original["texto"]):
        problemas.append("a tradução cortou ou aumentou o texto")
    if fora := grandezas(portugues) - grandezas(ingles, True):
        problemas.append("números que não estão no original: " + ", ".join(sorted(map(str, fora))))
    if re.search(r"R\$", portugues) and not re.search(r"R\$", ingles):
        problemas.append("a moeda mudou")
    # Só o título é publicado como veio da tradução. No texto, traduzir() põe em minúscula o nome que o original não tem,
    # e a conferência seguinte recusa a frase que usar esse nome.
    if estranhos := nomes_so_da_traducao(traducao["titulo"], ingles):
        problemas.append("nomes do título que não estão no original (se não for nome, use minúscula): " + ", ".join(sorted(estranhos)))
    lista = re.findall(r"[\wÀ-ÿ]+", traducao["texto"].lower())
    if sum(p in PORTUGUES for p in lista) < 0.15 * len(lista):
        problemas.append("não parece português")
    if len(traducao["titulo"]) > TITULO_MAXIMO or SUSPEITO.search(traducao["titulo"]):
        problemas.append("título grande demais ou com código")
    return problemas


def falha_no_original(r, original):
    """Cada frase da edição também precisa de prova no texto em inglês, para um erro de tradução não passar."""
    if r["situacao"] != "confirma":
        return "o original em inglês não confirma"
    if not prova_existe(r["prova"], original):
        return "a prova não está no original em inglês"
    if grandezas(r["frase"]) - grandezas(r["prova"], True):
        return "o número não está na prova em inglês"
    frase = sem_acento(r["frase"])
    if NEGA_INGLES.search(r["prova"].lower()) and not NEGACAO.search(frase):
        return "o original nega e a frase não"
    if DUVIDA_INGLES.search(r["prova"]) and not (MANTEM_RESSALVA.search(frase) or RESSALVA.search(frase)):
        return "o original trata como dúvida ou fala de alguém, e a frase dá como certo"
    return None


E_SIM = re.compile(r"\b(e|mas) sim\b")
FALTA_SABER = re.compile(r"\b(resta|falta) saber\b")  # outro jeito de escrever "não se sabe"
NEGA = "uma nega e a outra não; conte também o que a fonte nega ou troque por outro fato"
SEM_PROVA = "a prova apontada não está na fonte"
SEM_NUMERO = "o número da frase não está no trecho que serve de prova"


# "Cerca de 75%" não pode virar "75%", nem "até 10" virar "10". Cada grupo aceita as próprias variações.
LIMITE_DO_NUMERO = [re.compile(rf"\b(?:{p})\s+(?:de |a |r\$ ?|us\$ ?|\$ ?|os |as |uns |umas )*(\d+(?:[.,]\d+)*)") for p in (
    "cerca|aproximadamente|quase|em torno|por volta|perto|proximo", "mais|acima|superior|ultrapassa\\w*|passa\\w*", "menos|abaixo|inferior", "ate|no maximo|maximo|limite", "pelo menos|ao menos|no minimo|minimo|a partir")]


def perdeu_o_limite(frase, prova):
    """Números que na prova vêm com 'cerca de', 'mais de', 'até' ou parecido, e na frase aparecem secos."""
    frase, prova = simples(frase), simples(prova)
    todos = {valor(n) for n in re.findall(r"\d+(?:[.,]\d+)*", frase)}
    perdidos = set()
    for grupo in LIMITE_DO_NUMERO:
        perdidos |= ({valor(n) for n in grupo.findall(prova)} - {valor(n) for n in grupo.findall(frase)}) & todos
    return perdidos


def falha(r, item):
    """O que há de errado com uma frase e a prova dela. None quer dizer que passou."""
    frase, prova = (GRUDADAS.sub(" ", sem_acento(r[c])) for c in ("frase", "prova"))
    if r["situacao"] != "confirma":
        return "a fonte não confirma"
    if not prova_existe(r["prova"], item):
        return SEM_PROVA
    if numeros(r["frase"]) - numeros(r["prova"]):
        return SEM_NUMERO
    if perdeu_o_limite(r["frase"], r["prova"]):
        return "o número perdeu o cerca de, mais de, menos de, até ou pelo menos que tem na fonte"
    if RESSALVA.search(prova) and not MANTEM_RESSALVA.search(frase):
        return "a fonte atribui a alguém ou não dá como certo, e a frase dá"
    prova = FALTA_SABER.sub("nao se sabe", prova)
    if (NEGACAO_FORTE.search(prova) and not NEGACAO.search(frase)) or (NEGACAO_FORTE.search(frase) and not NEGACAO.search(prova)):
        return NEGA
    if E_SIM.search(frase) and not E_SIM.search(prova):
        return "o contraste com 'e sim' muda o sentido da fonte"
    return None


def sem_prova(revisao, item):
    """Posições em que só a prova está ruim. Vale pedir a prova outra vez, sem mexer no texto."""
    return [n for n, r in enumerate(revisao) if falha(r, item) in (SEM_PROVA, SEM_NUMERO)]


def conferir_revisao(revisao, resumo, item):
    """A segunda leitura aponta as provas; aqui o código confere cada uma. Toda frase precisa de prova."""
    if [r["frase"] for r in revisao] != frases_de(resumo["aconteceu"]):
        return ["a revisão não cobriu todas as frases"]
    return falhas(revisao, item)


def falhas(revisao, item):
    return [f"{motivo}: {r['frase']}" + na_fonte(r["prova"] if prova_existe(r["prova"], item) else "") for r in revisao if (motivo := falha(r, item))]


def conferir_edicao(edicao, itens, minimo, data_curta):
    """Última conferência, com a edição pronta: tudo tem de bater com um item que veio mesmo do feed."""
    por_link = {i["link"]: i for i in itens}
    problemas = []
    noticias = edicao["noticias"]
    if len(noticias) < minimo or len({n["fontes"][0]["link"] for n in noticias}) != len(noticias):
        problemas.append("poucas notícias ou notícia repetida")
    for n in noticias:
        fonte, = n["fontes"]
        item = por_link.get(fonte["link"])
        if not item or (n["titulo"], fonte["nome"], fonte["data"]) != (item["titulo"], item["fonte"], data_curta(item)):
            problemas.append(f"não bate com o feed: {n['titulo']}")
        else:
            problemas += conferir({c: n[c] for c in LIMITES}, item)
    return problemas


def conferir_pagina(pagina, modelo, edicao, imagens):
    """A página pronta só pode ter os links do modelo e os do feed, e as imagens do modelo e as nossas ilustrações."""
    def achar(padrao, texto):
        return {unquote(unescape(u)).strip() for u in re.findall(padrao, texto, re.I)}
    href = r"""href\s*=\s*["']([^"']*)"""
    figura = r"""(?:(?:src|srcset|background|poster)\s*=\s*["']|url\(\s*["']?)([^"')]*)"""
    links = achar(href, pagina) - achar(href, modelo) - {unquote(f["link"]) for n in edicao["noticias"] for f in n["fontes"]} - {unquote(q["fonte"]["link"]) for q in edicao.get("quadros", [])}
    figuras = achar(figura, pagina) - achar(figura, modelo) - imagens
    return [f"link desconhecido na página: {u}" for u in sorted(links)] + [f"imagem desconhecida na página: {u}" for u in sorted(figuras)]
