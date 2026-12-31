"""Pedidos às APIs. Nunca mostra a chave nem o corpo da resposta de erro."""
import json
import re
import time
import urllib.error
import urllib.request

import coleta


MOTIVOS = {401: "recusou a chave", 402: "está sem crédito", 429: "atingiu o limite de uso"}


class Falha(Exception):
    pass


class SemDesvio(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # um desvio levaria a chave para outro endereço
        return None


def pedir(quem, metodo, url, cabecalhos, corpo=None, espera=30, tentativas=1):
    """Só repita (tentativas > 1) pedidos que podem ser feitos duas vezes sem dano."""
    if not re.match(r"https://|http://127\.0\.0\.1:", url):
        raise Falha(f"{quem}: endereço sem https")
    dados = json.dumps(corpo).encode() if corpo is not None else None
    abridor = urllib.request.build_opener(SemDesvio, urllib.request.HTTPSHandler(context=coleta.certificados()))
    for tentativa in range(1, tentativas + 1):
        pedido = urllib.request.Request(url, dados, {"Accept": "application/json", "Content-Type": "application/json", **cabecalhos}, method=metodo)
        try:
            with abridor.open(pedido, timeout=espera) as resposta:
                texto = resposta.read()
                return json.loads(texto) if texto.strip() else {}
        except urllib.error.HTTPError as erro:
            motivo, repetir = MOTIVOS.get(erro.code, f"respondeu {erro.code}"), erro.code == 429 or erro.code >= 500
        except (OSError, ValueError):
            motivo, repetir = "não deu resposta válida", True
        if not repetir or tentativa == tentativas:
            raise Falha(f"{quem} {motivo} em {metodo} {url.split('?')[0]}") from None
        time.sleep(5 * tentativa)
