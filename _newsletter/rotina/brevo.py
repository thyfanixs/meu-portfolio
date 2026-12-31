"""Etapas do Brevo: criar o rascunho, avisar Thyfani e enviar. Sem --fazer, só mostra o que faria.

python3 _newsletter/rotina/brevo.py rascunho [--fazer]     cria a campanha do dia, sem enviar
python3 _newsletter/rotina/brevo.py avisar [--fazer]       manda só para Thyfani a edição, as provas e o botão de aprovar
python3 _newsletter/rotina/brevo.py sem-edicao [--fazer]   avisa só Thyfani que hoje não há edição
python3 _newsletter/rotina/brevo.py enviar [--fazer]       envia a campanha do dia para a lista

No modo rascunho, "enviar" só funciona depois que o GitHub confirma a aprovação de Thyfani nesta mesma rodada.
A chave vem só do segredo BREVO_API_KEY e nunca aparece nas mensagens.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import aprovacao
import montagem
import rede
from montagem import seguro
from rede import Falha
from rotina import BRASILIA, SAIDA

API = "https://api.brevo.com/v3"
REMETENTE = {"name": "Thyfani Xavier", "email": "newsletter@thyfani.com.br"}


def pedir(metodo, caminho, chave, corpo=None, api=API):
    return rede.pedir("O Brevo", metodo, api + caminho, {"api-key": chave}, corpo)  # sem repetir: um envio não pode sair duas vezes


def segredo(nome):
    achado = os.environ.get(nome, "").strip()
    if not achado:
        raise Falha(f"falta {nome}")
    return achado


def nome_da_campanha(dia):
    return f"Newsletter {dia}"


def campanha(edicao, lista):
    if edicao.get("simulacao"):
        raise Falha("esta edição é uma simulação, com notícias inventadas")
    pagina = montagem.montar(edicao)
    if len(pagina.encode()) >= 1_000_000:
        raise Falha("o HTML passou de 1 MB")
    return {"name": nome_da_campanha(edicao["dia"]), "subject": edicao["titulo_email"], "sender": REMETENTE,
            "htmlContent": pagina, "recipients": {"listIds": [int(lista)]}}  # sem scheduledAt, o Brevo cria como rascunho


def do_dia(dia, chave, api=API):
    recentes = pedir("GET", "/emailCampaigns?limit=50&sort=desc&excludeHtmlContent=true", chave, api=api).get("campaigns") or []
    return [c for c in recentes if c.get("name") == nome_da_campanha(dia)]


def criar_rascunho(edicao, chave, lista, api=API):
    corpo = campanha(edicao, lista)
    antigas = do_dia(edicao["dia"], chave, api)
    if antigas:  # Thyfani recusou e a edição foi refeita: troca o conteúdo do rascunho. Campanha enviada não é mexida.
        numero = antigas[0]["id"]
        if len(antigas) != 1 or pedir("GET", f"/emailCampaigns/{numero}", chave, api=api)["status"] != "draft":
            raise Falha("a edição deste dia já foi enviada, ou há mais de uma no Brevo; não criei outra")
        pedir("PUT", f"/emailCampaigns/{numero}", chave, corpo, api)
        return numero
    return pedir("POST", "/emailCampaigns", chave, corpo, api)["id"]


def enviar(dia, hoje, modo, aprovada, chave, lista, limite, api=API):
    """Envia uma vez só. `aprovada` é a resposta que o GitHub guardou para esta rodada."""
    if dia != hoje:
        raise Falha("a edição não é de hoje; notícia velha não é enviada")
    if modo != "automatico" and not (modo == "rascunho" and aprovada and aprovada[0] == "approved"):
        raise Falha("Thyfani ainda não aprovou esta edição")
    achadas = do_dia(dia, chave, api)
    if len(achadas) != 1:
        raise Falha(f"esperava uma campanha de hoje no Brevo e achei {len(achadas)}")
    atual = pedir("GET", f"/emailCampaigns/{achadas[0]['id']}", chave, api=api)
    if atual["status"] != "draft":
        raise Falha(f"a campanha não está mais em rascunho ({atual['status']}); não enviei de novo")
    if atual["recipients"].get("lists") != [int(lista)]:
        raise Falha("a campanha aponta para outra lista de contatos")
    contagem = pedir("GET", f"/contacts/lists/{int(lista)}", chave, api=api)
    # O Brevo está aposentando totalSubscribers, que passou a vir 0. Vale o maior dos dois.
    pessoas = max(contagem.get("totalSubscribers") or 0, contagem.get("uniqueSubscribers") or 0)
    if not 0 < pessoas <= limite:
        raise Falha(f"a lista tem {pessoas} pessoas; o limite definido é {limite}")
    pedir("POST", f"/emailCampaigns/{achadas[0]['id']}/sendNow", chave, api=api)
    return pessoas


def caixa(conteudo):
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td align="center" bgcolor="#0f1a1a" '
            'style="padding:22px 16px;background-color:#0f1a1a;font-family:Georgia,serif;font-size:16px;line-height:24px;color:#e8e8f0">'
            f'<div style="max-width:600px;text-align:left">{conteudo}</div></td></tr></table>')


def paragrafo(texto):
    return f'<p style="margin:0 0 12px">{texto}</p>'


def email_de_aprovacao(edicao, relatorio, rodada, placar, modo):
    """O jornal como vai sair, com o botão em cima e, embaixo, cada frase ao lado do trecho que a prova."""
    pagina = montagem.montar(edicao).replace("{{ unsubscribe }}", "#").replace("{{ mirror }}", "#")
    if modo == "rascunho":
        topo = paragrafo("<strong>Esta edição espera a sua resposta.</strong> Ninguém da lista recebeu.")
        topo += paragrafo(f'<a href="{montagem.link(rodada)}" style="display:inline-block;padding:14px 22px;background-color:#00f5a0;color:#0a0a0f;font-weight:bold;text-decoration:none">Aprovar ou recusar</a>')
        topo += paragrafo("No GitHub, toque em Review deployments. Sem erro: aprove sem comentário. Com erro: escreva qual foi e recuse, ou corrija o rascunho no Brevo antes de aprovar. O comentário fica público.")
    else:
        topo = paragrafo("Modo automático: esta edição passou nas conferências e segue para a lista.")
    topo += paragrafo(seguro(placar))
    provas = paragrafo("<strong>De onde saiu cada frase</strong>")
    for n in relatorio["provas"]:
        provas += paragrafo(f'<a href="{montagem.link(n["link"])}" style="color:#00f5a0">{seguro(n["titulo"])}</a>')
        for f in n["frases"]:
            provas += paragrafo(f'{seguro(f["frase"])}<br><span style="color:#a9a9c2">{seguro("Na fonte: " + f["prova"])}{"<br>" + seguro("No original: " + f["original"]) if f.get("original") else ""}</span>')
    inicio = pagina.index(">", pagina.index("<body")) + 1
    fim = pagina.index("</body>")
    return pagina[:inicio] + caixa(topo) + pagina[inicio:fim] + caixa(provas) + pagina[fim:]


def principal():
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("etapa", choices=["rascunho", "avisar", "sem-edicao", "enviar"])
    opcoes.add_argument("--fazer", action="store_true")
    opcoes.add_argument("--pasta", type=Path, default=SAIDA)
    op = opcoes.parse_args()
    config = aprovacao.configuracao()
    modo = config["modo"]
    hoje = datetime.now(BRASILIA).strftime("%Y-%m-%d")
    repo, rodada = os.environ.get("GITHUB_REPOSITORY", "conta/repositorio"), os.environ.get("GITHUB_RUN_ID", "0")
    endereco = f"https://github.com/{repo}/actions/runs/{rodada}"

    if op.etapa == "enviar":
        if not op.fazer:
            print(f"Demonstração: enviaria a campanha de {hoje} (modo {modo}). Nada foi enviado.")
            return
        resposta = aprovacao.decisao(repo, rodada, segredo("GITHUB_TOKEN")) if modo == "rascunho" else None
        pessoas = enviar(hoje, hoje, modo, resposta, segredo("BREVO_API_KEY"), segredo("BREVO_LISTA_ID"), config["limite_lista"])
        print(f"Edição enviada para a lista, com {pessoas} pessoas.")
        return

    if op.etapa == "sem-edicao":
        assunto = f"Newsletter de {hoje}: não vai sair"
        html = caixa(paragrafo("Hoje não há edição: faltaram notícias aprovadas ou alguma etapa falhou. Nada foi enviado para a lista.")
                     + paragrafo(f'<a href="{montagem.link(endereco)}" style="color:#00f5a0">Ver o motivo</a>'))
    else:
        edicao = json.loads((op.pasta / f"{hoje}.json").read_text(encoding="utf-8"))
        if op.etapa == "rascunho":
            if not op.fazer:
                print(f"Demonstração: criaria o rascunho \"{nome_da_campanha(hoje)}\". Nada foi criado.")
                return
            numero = criar_rascunho(edicao, segredo("BREVO_API_KEY"), segredo("BREVO_LISTA_ID"))
            print(f"Rascunho {numero} criado no Brevo. Nada foi enviado.")
            return
        relatorio = json.loads((op.pasta / f"{hoje}.relatorio.json").read_text(encoding="utf-8"))
        placar = "O placar das edições aparece quando a rotina roda no GitHub."
        if os.environ.get("GITHUB_TOKEN"):
            linhas = aprovacao.historico(repo, segredo("GITHUB_TOKEN"), config["contar_desde"])
            placar = f"Edições seguidas sem correção: {aprovacao.sequencia(linhas)} de {config['meta_sem_correcao']}."
        assunto = f"{'Aprovar' if modo == 'rascunho' else 'Cópia'}: {edicao['titulo_email']}"
        html = email_de_aprovacao(edicao, relatorio, endereco, placar, modo)

    if not op.fazer:
        copia = op.pasta / f"{hoje}.aviso.html"
        copia.write_text(montagem.previa(html), encoding="utf-8")
        print(f"Demonstração: mandaria só para Thyfani \"{assunto}\". Nada foi enviado. Prévia: {copia}")
        return
    if op.etapa == "avisar" and edicao.get("simulacao"):
        raise Falha("esta edição é uma simulação")
    pedir("POST", "/smtp/email", segredo("BREVO_API_KEY"), {"sender": REMETENTE, "to": [{"email": segredo("AVISO_EMAIL")}], "subject": assunto, "htmlContent": html})
    print("Aviso enviado só para Thyfani.")


if __name__ == "__main__":
    try:
        principal()
    except Falha as erro:
        sys.exit(f"Parei: {erro}")
