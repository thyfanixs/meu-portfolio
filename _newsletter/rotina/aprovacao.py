"""Lê no GitHub quem aprovou cada edição e conta quantas saíram sem correção. Só lê; não muda nada.

O registro é o próprio histórico do GitHub: aprovar sem comentário quer dizer "sem erro";
aprovar ou recusar com comentário guarda o erro encontrado.

python3 _newsletter/rotina/aprovacao.py       (precisa de GITHUB_TOKEN e GITHUB_REPOSITORY)
"""
import json
import os
import sys
from pathlib import Path

import rede

AMBIENTE = "newsletter-aprovar"
FLUXO = "newsletter.yml"
CONFIG = Path(__file__).resolve().parent / "envio.json"
API = "https://api.github.com"


def configuracao():
    c = json.loads(CONFIG.read_text(encoding="utf-8"))
    if c["modo"] not in ("rascunho", "automatico"):  # erro de digitação não pode liberar o envio
        raise rede.Falha("o modo em envio.json precisa ser rascunho ou automatico")
    return c


def ler(caminho, token, api=API):
    return rede.pedir("O GitHub", "GET", api + caminho, {"Authorization": f"Bearer {token}", "X-GitHub-Api-Version": "2022-11-28"}, tentativas=3)


def decisao(repo, rodada, token, api=API):
    """A resposta de Thyfani a uma rodada: (estado, comentário), ou None se não houve. Só vale a de quem é dono do repositório."""
    dono = repo.split("/")[0].lower()
    respostas = [r for r in ler(f"/repos/{repo}/actions/runs/{int(rodada)}/approvals", token, api)
                 if (r.get("user") or {}).get("login", "").lower() == dono and r["state"] in ("approved", "rejected")
                 and any(a["name"] == AMBIENTE for a in r["environments"])]
    if any(r["state"] == "rejected" for r in respostas):
        return "rejected", next(r["comment"] for r in respostas if r["state"] == "rejected")
    return ("approved", respostas[0]["comment"]) if respostas else None


def historico(repo, token, desde, api=API):
    """Da mais nova para a mais antiga: [{dia, resultado, comentario}]."""
    rodadas = ler(f"/repos/{repo}/actions/workflows/{FLUXO}/runs?per_page=60&created=%3E%3D{desde}", token, api)["workflow_runs"]
    linhas = []
    for r in rodadas:
        resposta = decisao(repo, r["id"], token, api)
        if resposta:
            comentario = (resposta[1] or "").strip()
            limpa = resposta[0] == "approved" and comentario.lower().rstrip(".!") in ("", "ok")
            linhas.append({"dia": r["created_at"][:10], "resultado": "sem correção" if limpa else "corrigida" if resposta[0] == "approved" else "recusada", "comentario": comentario})
    return linhas


def sequencia(linhas):
    total = 0
    for linha in linhas:
        if linha["resultado"] != "sem correção":
            break
        total += 1
    return total


def principal():
    c = configuracao()
    linhas = historico(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"], c["contar_desde"])
    for linha in linhas:
        print(f"{linha['dia']}  {linha['resultado']}  {linha['comentario']}")
    print(f"Seguidas sem correção: {sequencia(linhas)} de {c['meta_sem_correcao']}. Modo: {c['modo']}.")


if __name__ == "__main__":
    try:
        principal()
    except rede.Falha as erro:
        sys.exit(f"Parei: {erro}")
