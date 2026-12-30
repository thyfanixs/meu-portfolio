"""Confere o texto escrito pelo modelo contra o texto da fonte. Não usa IA."""
import re

from coleta import sem_acento

LIMITES = {"titulo": (15, 95), "aconteceu": (120, 620), "importa": (60, 380)}
PERMITIDOS = {"ia", "brasil", "internet", "lgpd"}
COPIA = 11  # palavras seguidas iguais às da fonte

SUSPEITO = re.compile(r"https?:|www\.|\S+@\S+\.\S+|[<>{}\[\]`*#|]|\b(system|prompt|assistant|ignore|ignorar as instru)", re.I)
VAZIO = re.compile(r"como (uma )?(IA|intelig[êe]ncia artificial|modelo de linguagem),? (eu|n[ãa]o)|n[ãa]o (h[áa]|tenho) informa[çc][õo]es suficientes|o texto (diz|fornecido|informa|n[ãa]o)", re.I)
PORTUGUES = set("de a o que e do da em um uma para com não os as no na por mais dos das se ao ou como pode são é foi".split())
INGLES = set("the of and to in is that for with was are this from by".split())


def numeros(texto):
    achados = set()
    for n in re.findall(r"\d+(?:[.,]\d+)*", texto):
        achados.add(re.sub(r"[.,]", "", n).lstrip("0") or "0")
    return achados


def nomes_no_meio(texto):
    """Nomes próprios fora do começo de frase, e siglas ou nomes com número em qualquer lugar."""
    achados = set()
    for frase in re.split(r"(?<=[.!?:;])\s+|\n", texto):
        for posicao, palavra in enumerate(re.findall(r"[\wÀ-ÿ]+(?:-[\wÀ-ÿ]+)*", frase)):
            estranho = re.search(r"[A-ZÀ-Þ].*[A-ZÀ-Þ]", palavra) or (re.search(r"\d", palavra) and re.search(r"[A-Z]", palavra))
            if len(palavra) > 1 and (estranho or (posicao and palavra[0].isupper())):
                achados.add(palavra)
    return achados


def trecho_copiado(texto, fonte):
    b = re.findall(r"\w+", sem_acento(fonte))
    trechos = {tuple(b[i:i + COPIA]) for i in range(len(b) - COPIA + 1)}
    for frase in re.split(r"(?<=[.!?])\s+|\n", texto):
        originais = re.findall(r"\w+", frase)
        a = [sem_acento(p) for p in originais]
        for i in range(len(a) - COPIA + 1):
            # Nomes de produtos em sequência não têm como ser ditos de outro jeito.
            nomes = sum(p[0].isupper() or p[0].isdigit() for p in originais[i:i + COPIA])
            if nomes <= 3 and tuple(a[i:i + COPIA]) in trechos:
                return " ".join(a[i:i + COPIA])
    return None


def prova_existe(prova, item):
    """O trecho que o modelo aponta como prova precisa mesmo estar na fonte."""
    a, b = (re.findall(r"\w+", sem_acento(t)) for t in (prova, item["titulo"] + "\n" + item["texto"]))
    if len(a) < 3:
        return False
    trios = {tuple(b[i:i + 3]) for i in range(len(b) - 2)}
    achados = [tuple(a[i:i + 3]) in trios for i in range(len(a) - 2)]
    return sum(achados) >= 0.7 * len(achados)


def conferir(resumo, item):
    """Devolve a lista de problemas. Lista vazia quer dizer que passou."""
    problemas = []
    if set(resumo) != set(LIMITES) or not all(isinstance(v, str) for v in resumo.values()):
        return ["resposta fora do formato pedido"]
    fonte = item["titulo"] + "\n" + item["texto"]
    fonte_simples = sem_acento(fonte)
    palavras_fonte = set(re.findall(r"\w+", fonte_simples))
    tudo = "\n".join(resumo.values())
    for campo, (menor, maior) in LIMITES.items():
        if not menor <= len(resumo[campo]) <= maior:
            problemas.append(f"{campo} com {len(resumo[campo])} caracteres; o certo é de {menor} a {maior}")
    if SUSPEITO.search(tudo) or VAZIO.search(tudo):
        problemas.append("texto com link, código ou frase de robô")
    fora = numeros(tudo) - numeros(fonte)
    if fora:
        problemas.append("números que não estão na fonte: " + ", ".join(sorted(fora)))
    estranhos = {n for n in nomes_no_meio(tudo) if sem_acento(n) not in PERMITIDOS
                 and not all(p in palavras_fonte for p in re.findall(r"\w+", sem_acento(n)))}
    if estranhos:
        problemas.append("nomes que não estão na fonte: " + ", ".join(sorted(estranhos)))
    copia = trecho_copiado(tudo, fonte)
    if copia:
        problemas.append(f"trecho copiado da fonte: {copia}")
    lista = re.findall(r"[\wÀ-ÿ]+", tudo.lower())
    if sum(p in PORTUGUES for p in lista) < 0.15 * len(lista) or sum(p in INGLES for p in lista) > 0.04 * len(lista):
        problemas.append("não parece português")
    return problemas
