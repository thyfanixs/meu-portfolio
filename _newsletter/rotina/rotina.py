"""Coleta as notícias do dia, resume com um modelo local e gera a edição em HTML. Não envia nada.

python3 _newsletter/rotina/rotina.py --servidor /caminho/llama-server --modelo /caminho/modelo.gguf

Saída 0: edição pronta em saida/. Saída 3: poucas notícias boas, nenhuma edição. Outra: erro.
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import coleta
import modelo_local
import montagem
import verificacao

SAIDA = Path(__file__).resolve().parent / "saida"
BRASILIA = ZoneInfo("America/Sao_Paulo")
MINIMO, MAXIMO, POR_FONTE = 3, 4, 2


def escrever(modelo, item, registro):
    """Até duas tentativas. Só volta um texto que passou em todas as conferências."""
    correcao = None
    for tentativa in (1, 2):
        try:
            resumo = modelo.resumir(item, correcao)
            problemas = verificacao.conferir(resumo, item)
            if not problemas:
                problemas = [f"frase sem apoio na fonte: {f}" for f in modelo.revisar(item, resumo)]
        except (ValueError, KeyError, TypeError) as erro:
            resumo, problemas = None, [f"resposta inválida ({type(erro).__name__})"]
        registro.append({"titulo": item["titulo"], "fonte": item["fonte"], "tentativa": tentativa, "resumo": resumo, "problemas": problemas})
        if not problemas:
            return resumo
        correcao = problemas
    return None


def produzir(modelo, lista, agora, registro):
    curtas = lista[:12]
    if len(curtas) < MINIMO:
        return None
    for item, nota in zip(curtas, modelo.escolher(curtas)):
        item["utilidade"] = nota
    curtas = sorted((i for i in curtas if i["utilidade"] >= 2), key=lambda i: -(i["nota"] + 2 * i["utilidade"]))
    noticias, usadas = [], {}
    for item in curtas:
        if len(noticias) == MAXIMO:
            break
        if usadas.get(item["fonte"], 0) >= POR_FONTE:
            continue
        resumo = escrever(modelo, item, registro)
        if not resumo:
            continue
        usadas[item["fonte"]] = usadas.get(item["fonte"], 0) + 1
        # Categoria, link, nome da fonte e data são definidos por código, a partir do feed.
        noticias.append({"assunto": coleta.assunto(item), **resumo, "fontes": [{"nome": item["fonte"], "link": item["link"], "data": item["data"].astimezone(BRASILIA).strftime("%d/%m")}]})
    if len(noticias) < MINIMO:
        return None
    return {
        "dia": agora.astimezone(BRASILIA).strftime("%Y-%m-%d"),
        "titulo_email": noticias[0]["titulo"].rstrip("."),
        "previa": f"Também nesta edição: {noticias[1]['titulo'].rstrip('.')}.",
        "noticias": noticias,
    }


def principal():
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("--servidor", required=True)
    opcoes.add_argument("--modelo", required=True)
    opcoes.add_argument("--horas", type=int, default=30)
    opcoes.add_argument("--extra", action="append", default=[], help="opção a mais para o llama-server, por exemplo --extra=-ngl --extra=0")
    opcoes.add_argument("--so-coletar", action="store_true")
    op = opcoes.parse_args()

    agora = datetime.now(timezone.utc)
    dia = agora.astimezone(BRASILIA).strftime("%Y-%m-%d")
    SAIDA.mkdir(exist_ok=True)
    for sobra in SAIDA.glob(f"{dia}.*"):  # uma edição velha do mesmo dia não pode passar por nova
        sobra.unlink()
    arquivo_historico = SAIDA / "historico.json"
    historico = json.loads(arquivo_historico.read_text(encoding="utf-8")) if arquivo_historico.exists() else {}
    usados = {link for d, links in historico.items() if d != dia for link in links}

    avisos, registro = [], []
    lista = coleta.candidatas(coleta.coletar(agora, op.horas, avisos), usados, agora)
    print("\n".join(avisos))
    for i in lista[:15]:
        print(f"{i['nota']:6} {i['fonte']}: {i['titulo']}" + (f" (também em {', '.join(i['confirmada_por'])})" if i["confirmada_por"] else ""))
    if op.so_coletar:
        return 0

    inicio = time.time()
    with modelo_local.ligar(op.servidor, op.modelo, op.extra) as modelo:
        edicao = produzir(modelo, lista, agora, registro)
        gerados = modelo.gerados
    relatorio = {"modelo": Path(op.modelo).name, "segundos": round(time.time() - inicio), "palavras_do_modelo_em_tokens": gerados, "avisos": avisos, "tentativas": registro}
    (SAIDA / f"{dia}.relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    recusadas = sum(bool(r["problemas"]) for r in registro)
    print(f"{len(registro)} textos escritos, {recusadas} recusados, {relatorio['segundos']} segundos")
    if not edicao:
        print("Sem edição: não houve pelo menos três notícias aprovadas.")
        return 3
    pagina = montagem.montar(edicao)
    (SAIDA / f"{dia}.html").write_text(pagina, encoding="utf-8")
    (SAIDA / f"{dia}.json").write_text(json.dumps(edicao, ensure_ascii=False, indent=2), encoding="utf-8")
    (SAIDA / f"{dia}.previa.html").write_text(montagem.previa(pagina), encoding="utf-8")
    historico[dia] = [f["link"] for n in edicao["noticias"] for f in n["fontes"]]
    recentes = dict(sorted(historico.items())[-30:])
    arquivo_historico.write_text(json.dumps(recentes, indent=2), encoding="utf-8")
    print(f"Edição pronta: {SAIDA / (dia + '.html')}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
