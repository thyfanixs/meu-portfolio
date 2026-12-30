"""Cria um RASCUNHO de campanha no Brevo. Não envia e não agenda.

Vem desligado em envio.json. A chave só é lida da variável BREVO_API_KEY, que vem de um segredo.
Sem --criar, mostra o que seria criado e não usa a internet.

python3 _newsletter/rotina/brevo.py _newsletter/rotina/saida/AAAA-MM-DD.json [--criar]
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import coleta
import montagem

PASTA = Path(__file__).resolve().parent
API = "https://api.brevo.com/v3"
REMETENTE = {"name": "Thyfani Xavier", "email": "newsletter@thyfani.com.br"}


class Falha(Exception):
    pass


class SemDesvio(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # um desvio levaria a chave para outro endereço
        return None


def pedir(metodo, caminho, chave, corpo=None, api=API):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(api + caminho, dados, {"api-key": chave, "Accept": "application/json", "Content-Type": "application/json"}, method=metodo)
    abridor = urllib.request.build_opener(SemDesvio, urllib.request.HTTPSHandler(context=coleta.certificados()))
    try:
        with abridor.open(pedido, timeout=30) as resposta:
            return json.load(resposta)
    except urllib.error.HTTPError as erro:
        raise Falha(f"o Brevo respondeu {erro.code} em {metodo} {caminho.split('?')[0]}") from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise Falha(f"sem resposta válida do Brevo em {metodo} {caminho.split('?')[0]}") from None


def campanha(edicao, lista=None):
    pagina = montagem.montar(edicao)
    if len(pagina.encode()) >= 1_000_000:
        raise Falha("o HTML passou de 1 MB")
    corpo = {"name": f"Newsletter {edicao['dia']}", "subject": edicao["titulo_email"], "sender": REMETENTE, "htmlContent": pagina}
    if lista:
        corpo["recipients"] = {"listIds": [int(lista)]}
    return corpo  # sem scheduledAt, o Brevo cria como rascunho


def criar_rascunho(edicao, chave, lista=None, api=API):
    corpo = campanha(edicao, lista)
    recentes = pedir("GET", "/emailCampaigns?limit=50&sort=desc&excludeHtmlContent=true", chave, api=api).get("campaigns") or []
    if any(c.get("name") == corpo["name"] for c in recentes):
        raise Falha("já existe uma campanha deste dia no Brevo; não criei outra")
    return pedir("POST", "/emailCampaigns", chave, corpo, api)["id"]


def principal():
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("edicao", type=Path)
    opcoes.add_argument("--criar", action="store_true")
    op = opcoes.parse_args()
    edicao = json.loads(op.edicao.read_text(encoding="utf-8"))
    modo = json.loads((PASTA / "envio.json").read_text(encoding="utf-8"))["modo"]
    corpo = campanha(edicao, os.environ.get("BREVO_LISTA_ID"))
    if not op.criar or modo != "rascunho":
        print(json.dumps({**corpo, "htmlContent": f"{len(corpo['htmlContent'])} caracteres"}, ensure_ascii=False, indent=2))
        print(f"Só demonstração (modo: {modo}). Nada foi criado no Brevo.")
        return 0
    chave = os.environ.get("BREVO_API_KEY")
    if not chave:
        raise Falha("falta o segredo BREVO_API_KEY")
    numero = criar_rascunho(edicao, chave, os.environ.get("BREVO_LISTA_ID"))
    print(f"Rascunho {numero} criado. Abra o Brevo para revisar e enviar.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(principal())
    except Falha as erro:
        sys.exit(f"Parei: {erro}")
