"""python3 _newsletter/rotina/testes.py   (não usa a internet nem o modelo)"""
import json
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import brevo
import coleta
import montagem
import rotina
import verificacao

AGORA = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
FONTE = {"nome": "Teste", "sites": ["exemplo.com"], "texto": "completo", "so_ia": True, "peso": 1, "ignorar_caminhos": []}
TEXTO = ("A empresa Acme anunciou nesta terça que o assistente Zeta vai deixar de guardar conversas por 90 dias. "
         "A mudança vale para contas pagas e começa em março. Quem usa a versão grátis continua com a regra antiga. ") * 6
BOM = {"titulo": "Acme muda o tempo de guarda das conversas",
       "aconteceu": "A Acme informou que o Zeta não vai mais manter por 90 dias o que é conversado nas contas pagas. A regra nova começa em março, e as contas grátis ficam como estão.",
       "importa": "Se a sua equipe usa a conta grátis, nada muda agora. Evite colar dados de clientes nas conversas."}


def item(titulo="Acme muda regra do assistente de IA", texto=TEXTO, n=1, fonte="Teste", **mais):
    return {"titulo": titulo, "texto": texto, "link": f"https://exemplo.com/{n}", "data": AGORA - timedelta(hours=2), "fonte": fonte,
            "completo": True, "peso": 1, "so_ia": True, "ignorar": [], **mais}


def edicao(n=4):
    return {"dia": "2026-12-30", "titulo_email": "Teste", "previa": "Prévia", "noticias": [
        {**BOM, "fontes": [{"nome": "Teste", "link": f"https://exemplo.com/{i}", "data": "30/12"}]} for i in range(n)]}


class ModeloFalso:
    def __init__(self, resumo=BOM, erradas=()):
        self.resumo, self.erradas, self.pedidos = resumo, list(erradas), 0

    def escolher(self, itens):
        return [3] * len(itens)

    def resumir(self, item, correcao=None):
        self.pedidos += 1
        return dict(self.resumo)

    def revisar(self, item, resumo):
        return self.erradas


class Coleta(unittest.TestCase):
    def test_le_rss_e_tira_rastreio_e_invisiveis(self):
        rss = ("<rss><channel><item><title>IA &amp; trabalho</title><link>https://www.exemplo.com/a?utm_source=x#y</link>"
               "<pubDate>Wed, 30 Dec 2026 10:00:00 +0000</pubDate><description>&lt;p&gt;Oi\u200b&lt;script&gt;mal()&lt;/script&gt; mundo&lt;/p&gt;</description></item></channel></rss>")
        lido, = coleta.ler_feed(rss.encode(), FONTE)
        self.assertEqual((lido["titulo"], lido["link"], lido["texto"]), ("IA & trabalho", "https://www.exemplo.com/a", "Oi mundo"))

    def test_recusa_link_de_fora_e_entidade(self):
        for ruim in ("http://exemplo.com/a", "https://exemplo.com.mal.net/a", "https://a@exemplo.com/", "javascript:alert(1)", "https://exemplo.com/{{x}}"):
            self.assertIsNone(coleta.link_limpo(ruim, ["exemplo.com"]), ruim)
        with self.assertRaises(ValueError):
            coleta.ler_feed(b'<!DOCTYPE x [<!ENTITY a "b">]><rss/>', FONTE)

    def test_junta_a_mesma_noticia_em_dois_idiomas(self):
        a = item("Hacker invade Google e rouba código do Gemini", "O Gemini Carbon e o Gemini Hydrogen, do Google, foram copiados.", 1)
        b = item("Google’s Gemini AI code breach is being investigated", "Google said Gemini Hydrogen and Carbon code was copied.", 2, "Outra")
        c = item("How to get the AI pop-ups in your Google Docs to go away", "Google Docs shows Gemini pop-ups.", 3, "Outra")
        self.assertEqual(sorted(len(g) for g in coleta.agrupar([a, b, c])), [1, 2])

    def test_nao_repete_edicao_anterior_nem_usa_texto_curto(self):
        self.assertEqual(coleta.candidatas([item()], {"https://exemplo.com/1"}, AGORA), [])
        self.assertEqual(coleta.candidatas([item(texto="Curto.")], set(), AGORA), [])
        self.assertEqual(len(coleta.candidatas([item()], set(), AGORA)), 1)


class Verificacao(unittest.TestCase):
    def recusa(self, **mudanca):
        return " | ".join(verificacao.conferir({**BOM, **mudanca}, item()))

    def test_aceita_texto_fiel(self):
        self.assertEqual(verificacao.conferir(BOM, item()), [])

    def test_recusa_erros(self):
        self.assertIn("números", self.recusa(importa=BOM["importa"] + " São 45 dias."))
        self.assertIn("nomes", self.recusa(importa=BOM["importa"] + " A regra segue a Microsoft."))
        self.assertIn("link", self.recusa(importa=BOM["importa"] + " Veja em https://mal.com agora."))
        self.assertIn("copiado", self.recusa(aconteceu="A empresa Acme anunciou nesta terça que o assistente Zeta vai deixar de guardar conversas por 90 dias. Isso começa em março, só nas contas pagas."))
        self.assertIn("português", self.recusa(aconteceu="The company said that the assistant is going to stop keeping the chats of the paid accounts for this period of time and it starts soon."))
        self.assertIn("formato", " ".join(verificacao.conferir({"titulo": "x"}, item())))


    def test_prova_precisa_estar_na_fonte(self):
        self.assertTrue(verificacao.prova_existe("A mudança vale para contas pagas e começa em março", item()))
        self.assertFalse(verificacao.prova_existe("A empresa vai demitir metade dos funcionários em março", item()))

    def test_tira_o_resumo_pronto_do_veiculo(self):
        self.assertEqual(coleta.limpar("<p>Resumo IA</p><p>Frase pronta.</p><p>Gerado com IA e revisado pela redação</p><p>Reportagem.</p>"), "Reportagem.")


class Fluxo(unittest.TestCase):
    def itens(self, n):
        return [item(n=i, fonte=f"F{i}", nota=1.0, confirmada_por=[]) for i in range(n)]

    def test_links_e_datas_vem_do_feed(self):
        pronta = rotina.produzir(ModeloFalso(), self.itens(5), AGORA, [])
        self.assertEqual([n["fontes"][0]["link"] for n in pronta["noticias"]], [f"https://exemplo.com/{i}" for i in range(4)])
        self.assertEqual(pronta["noticias"][0]["fontes"][0]["data"], "30/12")

    def test_sem_edicao_com_poucas_noticias_ou_reprovadas(self):
        self.assertIsNone(rotina.produzir(ModeloFalso(), self.itens(2), AGORA, []))
        self.assertIsNone(rotina.produzir(ModeloFalso(erradas=["x"]), self.itens(6), AGORA, []))
        modelo = ModeloFalso({**BOM, "importa": BOM["importa"] + " São 45 dias."})
        self.assertIsNone(rotina.produzir(modelo, self.itens(3), AGORA, []))
        self.assertEqual(modelo.pedidos, 6)  # duas tentativas em cada


class Pagina(unittest.TestCase):
    def test_monta_de_tres_a_cinco_e_neutraliza_codigo(self):
        for n in (3, 4, 5):
            e = edicao(n)
            e["noticias"][0] = {**e["noticias"][0], "titulo": "<script>{{ unsubscribe }}</script>"}
            pagina = montagem.montar(e)
            self.assertNotIn("<script", pagina)
            self.assertEqual(pagina.count("{{"), 2)
            self.assertEqual(pagina.count("<table"), pagina.count("</table>"))
        with self.assertRaises(ValueError):
            montagem.link("javascript:alert(1)")


class Brevo(unittest.TestCase):
    def setUp(self):
        teste = self
        teste.pedidos, teste.existentes, teste.codigo = [], [], 201

        class Servidor(BaseHTTPRequestHandler):
            def responder(self, codigo, corpo):
                self.send_response(codigo)
                self.end_headers()
                self.wfile.write(json.dumps(corpo).encode())

            def do_GET(self):
                self.responder(200, {"campaigns": [{"name": n} for n in teste.existentes]})

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                teste.pedidos.append((self.path, self.headers["api-key"], corpo))
                self.responder(teste.codigo, {"id": 7})

            def log_message(self, *args):
                pass

        self.servidor = HTTPServer(("127.0.0.1", 0), Servidor)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.api = f"http://127.0.0.1:{self.servidor.server_port}"
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)

    def test_cria_so_rascunho(self):
        self.assertEqual(brevo.criar_rascunho(edicao(), "chave-falsa", "3", self.api), 7)
        (caminho, _, corpo), = self.pedidos
        self.assertEqual(caminho, "/emailCampaigns")
        self.assertNotIn("scheduledAt", corpo)
        self.assertEqual(corpo["recipients"], {"listIds": [3]})

    def test_nao_duplica_e_nao_mostra_a_chave(self):
        self.existentes = ["Newsletter 2026-12-30"]
        with self.assertRaises(brevo.Falha):
            brevo.criar_rascunho(edicao(), "chave-falsa", api=self.api)
        self.assertEqual(self.pedidos, [])
        self.existentes, self.codigo = [], 401
        with self.assertRaises(brevo.Falha) as erro:
            brevo.criar_rascunho(edicao(), "chave-falsa", api=self.api)
        self.assertNotIn("chave-falsa", str(erro.exception))

    def test_vem_desligado(self):
        self.assertEqual(json.loads((Path(brevo.__file__).parent / "envio.json").read_text())["modo"], "desligado")


if __name__ == "__main__":
    unittest.main()
