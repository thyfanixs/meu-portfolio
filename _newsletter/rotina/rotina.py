"""Coleta as notícias do dia, resume com a IA contratada, confere e gera a edição em HTML. Não envia nada.

DEEPSEEK_API_KEY=... python3 _newsletter/rotina/rotina.py      (no GitHub, a chave vem do segredo)
python3 _newsletter/rotina/rotina.py --simular              (notícias e respostas inventadas, sem chave e sem internet)

Saída 0: edição pronta em saida/. Saída 3: poucas notícias boas, nenhuma edição. Outra: erro.
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import coleta
import ia
import montagem
import quadros
import rede
import verificacao

SAIDA = Path(__file__).resolve().parent / "saida"
BRASILIA = ZoneInfo("America/Sao_Paulo")
MINIMO, MAXIMO, POR_FONTE, POR_NOME, CANDIDATAS = 4, 6, 2, 2, 35
JA_SAIU = Path(__file__).resolve().parent / "ja_saiu.json"  # links e frases que não podem voltar, postos à mão
INOVACOES = 2  # no máximo, por edição, e só depois das notícias de IA


def data_curta(item):
    return item["data"].astimezone(BRASILIA).strftime("%d/%m")


def nomes_do_titulo(item):
    """Empresas e pessoas do título. Serve para a edição não falar três vezes da mesma. Uma palavra comum que só
    abre o título com maiúscula não conta: o nome precisa aparecer também no meio de uma frase do texto."""
    achados = re.findall(r"\b[A-ZÀ-Ý][\wÀ-ÿ]{2,}", item["titulo"])
    return {coleta.sem_acento(n) for n in achados if coleta.sem_acento(n) not in verificacao.COMECOS and re.search(rf"[a-zà-ÿ0-9,] {re.escape(n)}\b", item["texto"])}


def escrever(modelo, item, registro, tentativas=2, ditas=()):
    """Tenta algumas vezes. Só volta um texto que passou em todas as conferências, com as provas.
    `ditas` são as frases das notícias que já entraram: nenhum fato sai duas vezes na mesma edição."""
    def conferir(resumo):
        return verificacao.conferir(resumo, item) + [f"repete um fato de outra notícia da edição, conte outro: {f}"
                                                     for f in verificacao.frases_de(str(resumo.get("aconteceu"))) if verificacao.repetida(f, ditas)]

    correcao = None
    for tentativa in range(1, tentativas + 1):
        resumo, provas, cortadas = None, [], []

        def sem_as_ruins(frases, ruins):
            """Se dá para tirar só as frases reprovadas, tira. Devolve as posições que ficaram."""
            fica = verificacao.cortar(frases, ruins) if ruins else None
            if fica:
                cortadas.extend(f for n, f in enumerate(frases) if n not in fica)
                resumo["aconteceu"] = " ".join(frases[n] for n in fica)
            return fica

        try:
            resumo = modelo.resumir(item, correcao)
            problemas = conferir(resumo)
            frases = verificacao.frases_de(resumo["aconteceu"])
            if problemas and sem_as_ruins(frases, {n for n, f in enumerate(frases) if verificacao.conferir_frases(f, item) or verificacao.repetida(f, ditas)}):
                problemas = conferir(resumo)
            if not problemas:
                provas = modelo.revisar(item, verificacao.frases_de(resumo["aconteceu"]))
                ruins = verificacao.sem_prova(provas, item)
                if ruins:  # o texto fica igual; só a prova é pedida outra vez
                    for n, nova in zip(ruins, modelo.revisar(item, [provas[n]["frase"] for n in ruins], True)):
                        provas[n] = nova
                problemas = verificacao.conferir_revisao(provas, resumo, item)
                fica = sem_as_ruins([p["frase"] for p in provas], {n for n, p in enumerate(provas) if verificacao.falha(p, item)})
                if fica:
                    provas = [provas[n] for n in fica]
                    problemas = conferir(resumo) + verificacao.conferir_revisao(provas, resumo, item)
                if not problemas and item.get("original"):
                    problemas = no_original(modelo, item, provas)
        except (ValueError, KeyError, TypeError, IndexError) as erro:
            problemas = [f"resposta inválida ({type(erro).__name__})"]
        registro.append({"titulo": item["titulo"], "fonte": item["fonte"], "tentativa": tentativa, "resumo": resumo, "cortadas": cortadas, "problemas": problemas})
        if not problemas:
            return resumo, provas
        correcao = problemas
    return None, []


def ja_ditas(historico):
    """Títulos e frases que saíram nos últimos sete dias. O histórico guarda também os links e o nome do desenho."""
    recentes = [texto for dia in {"0000-00-00", *sorted(historico)[-7:]} & set(historico) for texto in historico[dia]]
    return [t for t in recentes if " " in t]


def no_original(modelo, item, provas):
    """Confere as frases outra vez, agora com o texto em inglês, e guarda essa prova para quem aprova."""
    original, frases = item["original"], [p["frase"] for p in provas]
    achadas = modelo.revisar(original, frases)
    ruins = [n for n, r in enumerate(achadas) if verificacao.falha_no_original(r, original)]
    if ruins:
        for n, nova in zip(ruins, modelo.revisar(original, [frases[n] for n in ruins], True)):
            achadas[n] = nova
    for p, r in zip(provas, achadas):
        p["original"] = r["prova"]
    return [f"{motivo}: {r['frase']}" + verificacao.na_fonte(r["prova"] if verificacao.prova_existe(r["prova"], original) else "")
            for r in achadas if (motivo := verificacao.falha_no_original(r, original))]


def traduzir(modelo, item, registro, tentativas=3):
    """Troca título e texto pela tradução e guarda o original. Link, data e nome da fonte continuam os do feed."""
    original, problemas = {"titulo": item["titulo"], "texto": item["texto"][:4500]}, None
    for tentativa in range(1, tentativas + 1):
        try:
            traducao = modelo.traduzir(item, problemas)
            problemas = verificacao.conferir_traducao(traducao, original)
        except (ValueError, KeyError, TypeError, IndexError) as erro:
            traducao, problemas = None, [f"resposta inválida ({type(erro).__name__})"]
        if not problemas:
            texto = coleta.limpar(traducao["texto"])
            for nome in verificacao.nomes_so_da_traducao(texto, original["titulo"] + "\n" + original["texto"]):
                texto = re.sub(rf"\b{re.escape(nome)}\b", nome.lower(), texto)
            item.update(titulo=" ".join(traducao["titulo"].split()).rstrip("."), texto=texto, original=original)
            return True
        registro.append({"titulo": item["titulo"], "fonte": item["fonte"], "tentativa": f"tradução {tentativa}", "resumo": traducao, "cortadas": [], "problemas": problemas})
    return False


def produzir(modelo, lista, agora, registro, provas, ditas=()):
    ditas = list(ditas)
    # A mesma história com outro título ou em outro site também é repetição.
    def ja_saiu(titulo):
        return verificacao.repetida(titulo, ditas) or any(coleta.mesmo_titulo(titulo, d) for d in ditas)
    lista = [i for i in lista if not ja_saiu(i["titulo"])]
    curtas = [i for i in lista if len(i["titulo"]) <= verificacao.TITULO_MAXIMO and not verificacao.SUSPEITO.search(i["titulo"])]
    comuns = [i for i in curtas if not i.get("inovacao") and not i.get("uso")]
    curtas = comuns[:CANDIDATAS] + [i for i in curtas if i.get("uso")][:12] + [i for i in curtas if i.get("inovacao")][:4 * INOVACOES]
    if len(curtas) < MINIMO:
        return None
    for item, nota in zip(curtas, modelo.escolher(curtas)):
        item["utilidade"] = nota
    curtas = sorted((i for i in curtas if i["utilidade"] >= 2), key=lambda i: (bool(i.get("inovacao")), bool(i.get("uso")), -(i["nota"] + 2 * i["utilidade"])))
    noticias, usadas, nomes, vaga_de_uso = [], {}, [], any(i.get("uso") for i in curtas)
    recusadas = []
    for rodada in (1, 2):
        fila = curtas if rodada == 1 else list(recusadas)
        if rodada == 2:  # dia fraco: quem foi recusada tem mais uma rodada, com anotações novas e a mesma conferência
            if len(noticias) >= MINIMO:
                break
            for item in fila:
                modelo.notas.pop(item["link"], None)
        for item in fila:
            if len(noticias) == MAXIMO:
                break
            if usadas.get(item["fonte"], 0) >= POR_FONTE or (item.get("inovacao") and sum(n["assunto"] == "Inovação" for n in noticias) >= INOVACOES):
                continue
            if item.get("uso"):
                if any(n["assunto"] == "Jeitos de usar" for n in noticias):
                    continue
            elif len(noticias) == MAXIMO - 1 and vaga_de_uso and not any(n["assunto"] == "Jeitos de usar" for n in noticias):
                continue  # guarda o último lugar para um jeito de usar IA
            if item.get("idioma", "pt") != "pt" and "original" not in item and (not traduzir(modelo, item, registro) or ja_saiu(item["titulo"])):
                continue
            if any(nomes.count(n) >= POR_NOME for n in nomes_do_titulo(item)):
                continue
            resumo, achadas = escrever(modelo, item, registro, 4, ditas)
            if not resumo:
                recusadas.append(item)
                continue
            nomes += nomes_do_titulo(item)
            ditas += verificacao.frases_de(resumo["aconteceu"])
            usadas[item["fonte"]] = usadas.get(item["fonte"], 0) + 1
            provas.append({"titulo": item["titulo"], "link": item["link"], "frases": achadas})
            # Título, link, nome da fonte e data são copiados do feed. A IA não escreve nenhum deles.
            noticias.append({"assunto": coleta.assunto(item), "titulo": item["titulo"], **resumo,
                             "fontes": [{"nome": item["fonte"], "link": item["link"], "data": data_curta(item)}]})
    noticias.sort(key=lambda n: (n["assunto"] == "Inovação", n["assunto"] == "Jeitos de usar"))
    if len(noticias) < MINIMO:
        return None
    return {
        "dia": agora.astimezone(BRASILIA).strftime("%Y-%m-%d"),
        "titulo_email": noticias[0]["titulo"].rstrip("."),
        "previa": " ".join(n["titulo"] if n["titulo"][-1] in ".!?" else n["titulo"] + "." for n in noticias[1:3]),
        "noticias": noticias,
    }


def fechar(modelo, lista, agora, registro, provas, historico, quadros_do_dia=lambda: []):
    """Produz, confere a edição inteira outra vez e monta a página. Devolve (edição, página) ou (None, None)."""
    edicao = produzir(modelo, lista, agora, registro, provas, ja_ditas(historico))
    if not edicao:
        return None, None
    edicao["quadros"] = quadros_do_dia()
    edicao["ilustracao"] = montagem.proxima_ilustracao(edicao["noticias"][0]["assunto"], historico)

    def montar_e_conferir():
        pagina = montagem.montar(edicao)
        return pagina, verificacao.conferir_edicao(edicao, lista, MINIMO, data_curta) + verificacao.conferir_pagina(
            pagina, montagem.MODELO.read_text(encoding="utf-8"), edicao, montagem.imagens())
    pagina, problemas = montar_e_conferir()
    if problemas and edicao["quadros"]:  # um quadro com defeito não pode derrubar as notícias: a edição sai sem a faixa
        print("quadros: tirados da edição; " + "; ".join(problemas))
        links = {q["fonte"]["link"] for q in edicao["quadros"]}
        provas[:] = [p for p in provas if p["link"] not in links]
        edicao["quadros"] = []
        pagina, problemas = montar_e_conferir()
    if problemas:
        raise rede.Falha("a conferência final recusou a edição: " + "; ".join(problemas))
    return edicao, pagina


def amostra_de_quadros(dias, hoje, pasta, modelo):
    usados, avisos, registro, provas = {}, [], [], []
    for n in range(1, dias + 1):
        dia = hoje + timedelta(days=n)
        prontos = quadros.do_dia(modelo, dia, usados, avisos, registro, provas, traduzir, no_original)
        usados |= {q["fonte"]["link"]: dia.isoformat() for q in prontos}
    tudo = {"custo_em_dolar": round(modelo.custo(), 5), "avisos": avisos, "tentativas": registro, "provas": provas}
    (pasta / "quadros.amostra.json").write_text(json.dumps(tudo, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(provas)} quadros escritos, US$ {modelo.custo():.4f}", *avisos, sep="\n")
    return 0 if provas else 3


def principal():
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("--fornecedor", help="nome em ia.json; sem isto, vale a linha 'usar'")
    opcoes.add_argument("--horas", type=int, default=48)
    opcoes.add_argument("--so-coletar", action="store_true")
    opcoes.add_argument("--simular", action="store_true", help="notícias e respostas inventadas, para testar o caminho")
    opcoes.add_argument("--so-quadros", type=int, metavar="DIAS", help="escreve os quadros dos próximos dias, para ler antes; não faz edição")
    op = opcoes.parse_args()

    agora = datetime.now(timezone.utc)
    dia = agora.astimezone(BRASILIA).strftime("%Y-%m-%d")
    pasta = SAIDA / "simulacao" if op.simular else SAIDA
    pasta.mkdir(parents=True, exist_ok=True)
    if op.so_quadros:
        return amostra_de_quadros(op.so_quadros, agora.astimezone(BRASILIA).date(), pasta, ia.abrir(op.fornecedor))
    for sobra in pasta.glob(f"{dia}.*"):  # uma edição velha do mesmo dia não pode passar por nova
        sobra.unlink()
    arquivo_historico = pasta / "historico.json"
    historico = json.loads(arquivo_historico.read_text(encoding="utf-8")) if arquivo_historico.exists() and not op.simular else {}
    usados_nos_quadros = {link: d for link, d in historico.pop("quadros", {}).items() if d != dia}  # a edição refeita pode usar os mesmos
    if not op.simular:
        historico = {"0000-00-00": json.loads(JA_SAIU.read_text(encoding="utf-8")), **historico}
    usados = {link for d, links in historico.items() if d != dia for link in links}

    avisos, registro, provas = [], [], []
    if op.simular:
        import simulacao
        print("SIMULAÇÃO: notícias e respostas inventadas. Nenhuma IA foi usada.")
        lista, modelo = simulacao.itens(agora), simulacao.abrir()
    else:
        lista = coleta.candidatas(coleta.coletar(agora, op.horas, avisos), usados, agora)
        print("\n".join(avisos))
        for i in lista[:15]:
            print(f"{i['nota']:6} {i['fonte']}: {i['titulo']}" + (f" (também em {', '.join(i['confirmada_por'])})" if i["confirmada_por"] else ""))
        if op.so_coletar:
            return 0
        modelo = ia.abrir(op.fornecedor)

    inicio = time.time()
    try:
        edicao, pagina = fechar(modelo, lista, agora, registro, provas, {d: usado for d, usado in historico.items() if d != dia},
                                *([] if op.simular else [lambda: quadros.do_dia(modelo, agora.astimezone(BRASILIA).date(), usados_nos_quadros, avisos, registro, provas, traduzir, no_original)]))
    finally:  # o relatório sai mesmo quando algo falha
        relatorio = {"simulacao": op.simular, "modelo": modelo.config["modelo"], "segundos": round(time.time() - inicio), "pedidos": modelo.pedidos,
                     "tokens_lidos": modelo.entrada, "tokens_escritos": modelo.saida, "custo_em_dolar": round(modelo.custo(), 5),
                     "avisos": avisos, "anotacoes": modelo.notas, "tentativas": registro, "provas": provas}
        (pasta / f"{dia}.relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    recusadas = [r for r in registro if r["problemas"]]
    print(f"{len(registro)} textos escritos, {len(recusadas)} recusados, {modelo.pedidos} pedidos à IA, US$ {modelo.custo():.4f}")
    for r in recusadas:
        print(f"  recusado: {r['titulo']}\n    " + "\n    ".join(r["problemas"]))
    if not edicao:
        print(f"Sem edição: não houve pelo menos {MINIMO} notícias aprovadas.")
        return 3
    if op.simular:
        edicao["simulacao"] = True
    (pasta / f"{dia}.html").write_text(pagina, encoding="utf-8")
    (pasta / f"{dia}.json").write_text(json.dumps(edicao, ensure_ascii=False, indent=2), encoding="utf-8")
    (pasta / f"{dia}.previa.html").write_text(montagem.previa(pagina), encoding="utf-8")
    historico[dia] = [f["link"] for n in edicao["noticias"] for f in n["fontes"]] + [edicao["ilustracao"]]
    historico[dia] += [t for n in edicao["noticias"] for t in (n["titulo"], *verificacao.frases_de(n["aconteceu"]))]
    historico.pop("0000-00-00", None)
    usados_nos_quadros |= {q["fonte"]["link"]: dia for q in edicao["quadros"]}
    arquivo_historico.write_text(json.dumps({**dict(sorted(historico.items())[-30:]), "quadros": usados_nos_quadros}, indent=2), encoding="utf-8")
    print("\n".join(a for a in avisos if a.startswith("quadros:")))
    print(f"Edição pronta: {pasta / (dia + '.html')}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except rede.Falha as erro:
        sys.exit(f"Parei: {erro}")
