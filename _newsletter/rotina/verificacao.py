"""Confere o texto escrito pela IA contra o texto da fonte. Tudo aqui é código; a IA não decide nada.

Na dúvida, recusa: uma recusa indevida custa uma segunda tentativa; uma invenção custaria a confiança de quem lê."""
import re
from urllib.parse import unquote
from html import unescape

from coleta import sem_acento

LIMITES = {"aconteceu": (120, 620), "importa": (60, 380)}
TITULO_MAXIMO = 140
PERMITIDOS = {"ia", "brasil", "internet", "lgpd"}
COPIA = 11  # palavras seguidas iguais às da fonte

SUSPEITO = re.compile(r"https?:|www\.|\S+@\S+\.\S+|[<>{}\[\]`*#|]|\b(system|prompt|assistant|ignore|ignorar as instru)", re.I)
VAZIO = re.compile(r"como (uma )?(IA|intelig[êe]ncia artificial|modelo de linguagem),? (eu|n[ãa]o)|n[ãa]o (h[áa]|tenho) informa[çc][õo]es suficientes|o texto (diz|fornecido|informa|n[ãa]o)", re.I)
PORTUGUES = set("de a o que e do da em um uma para com não os as no na por mais dos das se ao ou como pode são é foi".split())
INGLES = set("the of and to in is that for with was are this from by".split())

EXTENSO = {"dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12,
           "treze": 13, "quatorze": 14, "catorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30,
           "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100}
UNIDADE = r"mil\b|milh\w+|bilh\w+|trilh\w+|%|por cento|pontos|segundos?|minutos?|horas?|dias?|semanas?|mes(?:es)?\b|anos?|reais|dolares|euros"
# Só valem se a fonte também usar a palavra.
TEMPO_E_CONTA = re.compile(r"\b(janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|segunda-feira|terca-feira|quarta-feira|quinta-feira|"
                           r"sexta-feira|sabado|domingo|metade|dobro|triplo|terco|dezenas?|centenas?|milhares|maioria|primeir[oa]|maior|menor|unic[oa]|todos|todas|sempre|nunca)\b")
RELATIVO = re.compile(r"\b(hoje|ontem|amanha)\b")
ASPAS = re.compile(r"[\"“”«»„]([^\"“”«»„]+)[\"“”«»„]|(?<!\w)['‘]([^'‘’]+)['’](?!\w)")

RESSALVA = re.compile(r"\b(segundo|de acordo com|conforme|alega\w*|acusa\w*|investiga\w*|suspeit\w*|supost\w*|estima\w*|preve\w*|planeja\w*|pretende\w*|"
                      r"poderia\w*|poderao?|teria\w*|seria\w*|estaria\w*|haveria|rumor\w*|acredita\w*|sugere\w*|indica\w*|possivel\w*|provavel\w*|em testes?|testa\w*)\b")
MANTEM_RESSALVA = re.compile(RESSALVA.pattern[:-3] + r"|para (o|a|os|as) \w+,|diz\w*|disse\w*|afirm\w*|inform\w*|declar\w*|relat\w*|apont\w*|pode\w*|deve\w*|plano\w*|teste\w*|"
                             r"previs\w*|opini\w*|analise\w*|avali\w*|cogita\w*|estud\w*)\b")
NEGACAO = re.compile(r"\b(nao|sem|nem|nenhum\w*|nunca|jamais|deix\w*|par(ou|ar|aram)|imped\w*|evit\w*|proib\w*|desativ\w*|desligad\w*|suspen\w*|ainda|encerr\w*|cancel\w*|recus\w*|neg(ou|a|am|aram))\b")
CONSELHO = re.compile(r"\b(se|caso|vale|convem|evite|confira|verifique|revise|cuidado|prefira|guarde|use|teste|avalie|considere|pergunte|desconfie|mantenha|combine|peca|leia|acompanhe|"
                      r"observe|nada muda|nao muda|nao ha mudanca|recomend\w*|precis\w*|import\w*|dev\w*|ajud\w*|quem)\b")

# Palavras comuns que podem abrir uma frase. Qualquer outra precisa estar na fonte: pode ser um nome inventado.
COMECOS = set(sem_acento("""a o as os um uma uns umas ao aos à às de do da dos das em no na nos nas num numa por pelo pela pelos pelas para com sem sob sobre entre até desde
após antes depois durante contra segundo conforme como quando onde enquanto porque pois se caso embora mas porém e ou nem também ainda já agora então assim isso isto esse essa
esses essas este esta estes estas aquele aquela ele ela eles elas quem que qual quais cada todo toda todos todas outro outra outros outras muitos muitas alguns algumas nenhum
nenhuma não sim é são foi foram há houve será serão está estão era eram tem têm vai vão pode podem deve devem precisa precisam cabe vale convém evite confira verifique revise
prefira guarde use teste avalie considere pergunte desconfie mantenha combine peça leia acompanhe observe tome nada tudo ninguém alguém seu sua seus suas empresa empresas
usuário usuários pessoas trabalhadores profissionais equipes medida mudança recurso ferramenta ferramentas decisão novidade sistema regra regras projeto companhia pesquisadores
estudo dados especialistas funcionários clientes atualmente além apesar mesmo só apenas parte ambos ambas dois duas três""").split())


def frases_de(texto):
    return [f for f in re.split(r"(?<=[.!?])\s+|\n", texto) if len(f) > 3]


def frases_do_resumo(resumo):
    return [(campo, frase) for campo in LIMITES for frase in frases_de(resumo[campo])]


def simples(texto):
    """Sem acento, em minúsculas e com os números por extenso trocados por algarismos."""
    return re.sub(r"[a-z]+", lambda p: str(EXTENSO.get(p.group(), p.group())), sem_acento(texto))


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
    fonte = item["titulo"] + "\n" + item["texto"]
    fonte_simples = simples(fonte)
    tudo = "\n".join(resumo.values())
    for campo, (menor, maior) in LIMITES.items():
        if not menor <= len(resumo[campo]) <= maior:
            problemas.append(f"{campo} com {len(resumo[campo])} caracteres; o certo é de {menor} a {maior}")
    if SUSPEITO.search(tudo) or VAZIO.search(tudo):
        problemas.append("texto com link, código ou frase de robô")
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
        problemas.append("usa hoje, ontem ou amanhã, que mudam de sentido no dia da leitura")
    for achado in ASPAS.finditer(tudo):
        citacao = achado.group(1) or achado.group(2)
        if not contem(citacao, fonte):
            problemas.append(f"citação que não está na fonte: {citacao}")
    estranhos = nomes_de_fora(tudo, fonte)
    if estranhos:
        problemas.append("nomes que não estão na fonte (se for palavra comum, comece a frase de outro jeito): " + ", ".join(sorted(estranhos)))
    copia = trecho_copiado(tudo, fonte)
    if copia:
        problemas.append(f"trecho copiado da fonte: {copia}")
    lista = re.findall(r"[\wÀ-ÿ]+", tudo.lower())
    if sum(p in PORTUGUES for p in lista) < 0.15 * len(lista) or sum(p in INGLES for p in lista) > 0.04 * len(lista):
        problemas.append("não parece português")
    return problemas


def conferir_revisao(revisao, resumo, item):
    """A segunda leitura aponta as provas; aqui o código confere cada uma."""
    if [(r["campo"], r["frase"]) for r in revisao] != frases_do_resumo(resumo):
        return ["a revisão não cobriu todas as frases"]
    problemas = []
    for r in revisao:
        frase, prova = sem_acento(r["frase"]), sem_acento(r["prova"])
        if r["situacao"] == "conselho" and r["campo"] == "importa" and CONSELHO.search(frase) and not numeros(r["frase"]):
            continue
        if r["situacao"] != "confirma":
            motivo = "a fonte não confirma"
        elif not prova_existe(r["prova"], item):
            motivo = "a prova apontada não está na fonte"
        elif numeros(r["frase"]) - numeros(r["prova"]):
            motivo = "o número da frase não está no trecho que serve de prova"
        elif RESSALVA.search(prova) and not MANTEM_RESSALVA.search(frase):
            motivo = "a fonte atribui a alguém ou não dá como certo, e a frase dá"
        elif bool(NEGACAO.search(prova)) != bool(NEGACAO.search(frase)):
            motivo = "uma nega e a outra não"
        else:
            continue
        problemas.append(f"{motivo}: {r['frase']}")
    return problemas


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


def conferir_pagina(pagina, modelo, edicao):
    """A página pronta só pode ter os links do modelo e os do feed."""
    def links(t):
        return {unquote(unescape(u)) for u in re.findall(r'(?:href|src|background)="([^"]*)"', t)}
    sobra = links(pagina) - links(modelo) - {unquote(f["link"]) for n in edicao["noticias"] for f in n["fontes"]}
    return [f"link desconhecido na página: {u}" for u in sorted(sobra)]
