"""Escolhe e escreve os quadros da faixa "Dica de IA", "O que é" e "Curiosidade", sem ninguém repor a fila à mão.

Os temas vêm de temas.json: páginas de ajuda oficiais e verbetes da Wikipédia. A IA escreve só com o texto da página,
e cada frase precisa de prova, como nas notícias. Um tema só volta depois que todos os outros do mesmo tipo já saíram.
Se nenhum tema passar na conferência, a edição sai sem o quadro."""
import hashlib
import json
import re
import time
import urllib.error
from pathlib import Path
from urllib.parse import quote, urlencode

import coleta
import verificacao

TEMAS = Path(__file__).resolve().parent / "temas.json"
WIKI = "https://pt.wikipedia.org/"
MENOR, MAIOR, TITULO_MAXIMO, MINIMO_DA_PAGINA, MAXIMO_DA_PAGINA = 140, 480, 75, 500, 4300


def tipos_do_dia(dia):
    """Dica todo dia. O segundo quadro alterna."""
    return ["Dica de IA", "O que é" if dia.toordinal() % 2 else "Curiosidade"]


def temas(tipo, dados, avisos):
    """Lista de {titulo, link, fonte, idioma, ler}. `ler` é o endereço de onde sai o texto."""
    lista = [{"idioma": "pt", **t} for t in dados["paginas"] if t["tipo"] == tipo]
    for nome in dados["verbetes"].get(tipo, []):
        lista.append({"titulo": re.sub(r" \(.*\)$", "", nome), "fonte": "Wikipédia", "idioma": "pt", "link": WIKI + "wiki/" + quote(nome.replace(" ", "_")),
                      "ler": WIKI + "w/api.php?" + urlencode({"action": "query", "format": "json", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": nome})})
    if tipo == "Dica de IA":  # o índice da ajuda do Gemini cresce sozinho quando o Google publica páginas novas
        ajuda = dados["ajuda"]
        try:
            pagina = coleta.baixar(ajuda["indice"]).decode("utf-8", "replace")
        except Exception as erro:
            avisos.append(f"quadros: o índice de {ajuda['fonte']} não foi lido ({type(erro).__name__})")
            pagina = ""
        for numero, titulo in dict(re.findall(r'/gemini/answer/(\d+)[^>]*>([^<]{12,90})<', pagina)).items():
            titulo = " ".join(coleta.limpar(titulo).split())
            if re.search(ajuda["serve"], titulo) and not re.search(ajuda["nao_serve"], titulo, re.I):
                endereco = f"https://support.google.com/gemini/answer/{numero}?hl=pt-BR"
                lista.append({"titulo": titulo, "fonte": ajuda["fonte"], "idioma": "pt", "link": endereco, "ler": endereco})
    return lista


def fila(lista, usados, primeiro=()):
    """Primeiro os que nunca saíram: os escolhidos para abrir a série e o resto numa ordem embaralhada que não muda.
    Depois os que saíram há mais tempo."""
    vez = {titulo: n for n, titulo in enumerate(primeiro)}
    return sorted(lista, key=lambda t: (usados.get(t["link"], ""), vez.get(t["titulo"], len(vez)), hashlib.sha256(t["link"].encode()).hexdigest()))


def baixar(endereco, esperas=(5, 15)):
    """A Wikipédia às vezes pede para esperar (erro 429)."""
    for espera in (*esperas, None):
        try:
            return coleta.baixar(endereco).decode("utf-8", "replace")
        except urllib.error.HTTPError as erro:
            if erro.code != 429 or espera is None:
                raise
            time.sleep(espera)


def texto_da_pagina(tema, bruto):
    if tema["ler"].startswith(WIKI):
        pagina, = json.loads(bruto)["query"]["pages"].values()
        texto = re.split(r"\n=+ (?:Ver também|Referências|Bibliografia|Ligações externas|Notas)", pagina.get("extract", ""))[0]
        texto = re.sub(r"(?m)^=+ .* =+$", "", texto)
    elif tema["ler"].endswith((".md", ".mdx")):
        texto = re.sub(r"\A---\n.*?\n---\n", "", bruto, flags=re.S)
        texto = re.sub(r"```.*?```|(?m:^>[^\n]*$|^import [^\n]*$)", "", texto, flags=re.S)
        if tema.get("secao"):
            texto = re.split(r"(?m)^#{2,4} ", texto.split(tema["secao"], 1)[1].split("\n", 1)[1])[0]
        texto = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", texto)
        texto = re.sub(r"[*`#|]|<[^>]+>", "", texto)
    else:
        partes = re.split(r"<h1[^>]*>.*?</h1>", bruto, flags=re.S)
        texto = coleta.limpar(partes[1]) if len(partes) > 1 else ""  # sem achar onde a página começa, melhor não usar
        texto = re.split(r"\n(?:Isso foi útil|Precisa de mais ajuda|Recursos relacionados|Enviar feedback)", texto)[0]
    return coleta.limpar(texto.replace("<", " "))[:MAXIMO_DA_PAGINA]


# Palavras que quem está começando não conhece. Só passam quando são o próprio assunto do quadro.
DIFICIL = re.compile(r"\b[\w-]+\.(?:md|json|py|js|env)\b|\biterativ\w+|\bplayground\b|\bscripts?\b|\btokens?\b|\bdisparos?\b|\bshots?\b|\breposit[óo]rios?\b|\bdiret[óo]rios?\b|\bcoletor de lixo\b"
                     r"|\brenderiz\w+|\bAPIs?\b|\bframeworks?\b|\bback-?end\b|\bfront-?end\b|\blinha de comando\b|\bdepura\w+|\bpar[âa]metros?\b|\bsuplementos?\b|\bworkspace\b|\badmin\b", re.I)


def conferir(quadro, item):
    problemas = []
    dificeis = {p for p in DIFICIL.findall(quadro["titulo"] + " " + quadro["texto"]) if p.lower().rstrip("s") not in item["titulo"].lower()}
    if dificeis:
        problemas.append("palavras difíceis para quem está começando; diga de um jeito comum ou deixe de fora: " + ", ".join(sorted(dificeis)))
    if not MENOR <= len(quadro["texto"]) <= MAIOR:
        problemas.append(f"texto com {len(quadro['texto'])} caracteres; o certo é de {MENOR} a {MAIOR}")
    if not 8 <= len(quadro["titulo"]) <= TITULO_MAXIMO or quadro["titulo"][-1] in ".!?:":
        problemas.append(f"o título precisa ter até {TITULO_MAXIMO} caracteres, sem ponto no fim")
    for parte in (quadro["titulo"], quadro["texto"]):
        problemas += verificacao.conferir_frases(parte, item)
    if not verificacao.parece_portugues(quadro["texto"]):
        problemas.append("não parece português")
    return problemas


def escrever(modelo, item, registro, no_original, tentativas=4):
    """Devolve (quadro, provas) ou (None, []). O título também é conferido como uma frase."""
    correcao = None
    for tentativa in range(1, tentativas + 1):
        quadro = None
        try:
            quadro = modelo.quadro(item, correcao)
            problemas, provas = conferir(quadro, item), []
            if not problemas:
                frases = [quadro["titulo"], *verificacao.frases_de(quadro["texto"])]
                provas = modelo.revisar(item, frases)
                ruins = verificacao.sem_prova(provas, item)
                if ruins:
                    for n, nova in zip(ruins, modelo.revisar(item, [frases[n] for n in ruins], True)):
                        provas[n] = nova
                problemas = verificacao.falhas(provas, item)
                if not problemas and item.get("original"):
                    problemas = no_original(modelo, item, provas)
        except (ValueError, KeyError, TypeError, IndexError) as erro:
            problemas = [f"resposta inválida ({type(erro).__name__})"]
        registro.append({"titulo": item["titulo"], "fonte": item["fonte"], "tentativa": tentativa, "resumo": quadro, "cortadas": [], "problemas": problemas})
        if not problemas:
            return quadro, provas
        correcao = problemas
    return None, []


def do_dia(modelo, dia, usados, avisos, registro, provas, traduzir, no_original, tentar=4):
    """Os quadros da edição. Falha num tema passa para o próximo; falha em todos deixa a edição sem aquele quadro."""
    dados, prontos = json.loads(TEMAS.read_text(encoding="utf-8")), []
    for tipo in tipos_do_dia(dia):
        for tema in fila(temas(tipo, dados, avisos), usados, dados["primeiro"])[:tentar]:
            try:
                texto = texto_da_pagina(tema, baixar(tema["ler"]))
            except Exception as erro:
                avisos.append(f"quadros: {tema['titulo']} não foi lido ({type(erro).__name__})")
                continue
            if len(texto) < MINIMO_DA_PAGINA:
                avisos.append(f"quadros: {tema['titulo']} tem pouco texto")
                continue
            item = {"titulo": tema["titulo"], "texto": texto, "link": tema["link"], "fonte": tema["fonte"], "idioma": tema["idioma"], "quadro": tipo}
            if item["idioma"] != "pt" and not traduzir(modelo, item, registro):
                continue
            quadro, achadas = escrever(modelo, item, registro, no_original)
            if quadro:
                prontos.append({"tipo": tipo, **quadro, "fonte": {"nome": tema["fonte"], "link": tema["link"]}})
                provas.append({"titulo": f"{tipo}: {quadro['titulo']}", "link": tema["link"], "frases": achadas})
                break
        else:
            avisos.append(f"quadros: nenhum tema de {tipo} passou na conferência")
    return prontos
