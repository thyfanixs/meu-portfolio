"""Faz o papel da IA com respostas escritas à mão, em simulacao.json. Serve para testar o caminho, não a qualidade do texto.

Um servidor nesta máquina responde no mesmo formato da API, então a chamada de rede também é testada."""
import json
import re
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import ia
import verificacao

DADOS = json.loads((Path(__file__).resolve().parent / "simulacao.json").read_text(encoding="utf-8"))["noticias"]


def itens(agora):
    return [{"titulo": d["titulo"], "texto": d["texto"], "link": f"https://exemplo.com/{n}", "data": agora - timedelta(hours=2), "fonte": d["fonte"],
             "nota": 10 - n, "confirmada_por": []} for n, d in enumerate(DADOS, 1)]


def responder(corpo):
    mensagem = corpo["messages"][1]["content"]
    nome = corpo["response_format"]["json_schema"]["name"]
    if nome == "notas":
        return {campo: 3 for campo in corpo["response_format"]["json_schema"]["schema"]["properties"]}
    dado = next(d for d in DADOS if d["titulo"] in mensagem)
    if nome == "fatos":
        return {campo: dado["titulo"] if campo == "fato" else "" for campo in ia.CAMPOS}
    if nome == "resumo":
        segunda = "A versão anterior foi recusada" in mensagem
        r = dado["respostas"][-1 if segunda else 0]
        return {c: r[c] for c in verificacao.LIMITES}
    pedidas = re.findall(r"^f\d+\. (.+)$", mensagem, re.M)
    de_novo = "Na resposta anterior" in mensagem
    for r in dado["respostas"]:
        provas = dict(zip(verificacao.frases_de(r["aconteceu"]), r["provas"]))
        if all(f in provas for f in pedidas):
            # Repetir a própria frase como prova é o erro que a IA real cometeu.
            return {f"f{n}": {"prova": f if r.get("prova_ruim") and not de_novo else provas[f], "situacao": "confirma"} for n, f in enumerate(pedidas, 1)}


class Servidor(BaseHTTPRequestHandler):
    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        certo = self.path == "/v1/chat/completions" and self.headers["Authorization"] == "Bearer simulacao"
        self.send_response(200 if certo else 401)
        self.end_headers()
        if certo:
            conteudo = json.dumps(responder(corpo), ensure_ascii=False)
            self.wfile.write(json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": conteudo}}]}).encode())

    def log_message(self, *args):
        pass


def abrir():
    servidor = HTTPServer(("127.0.0.1", 0), Servidor)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return ia.IA({"endereco": f"http://127.0.0.1:{servidor.server_port}/v1", "modelo": "simulação", "formato": "json_schema",
                  "limite": "max_tokens", "extras": {}, "preco": [0, 0]}, "simulacao")
