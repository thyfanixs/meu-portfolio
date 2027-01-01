"""python3 _newsletter/rotina/testes.py   (não usa a internet nem a IA)"""
import json
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import aprovacao
import brevo
import coleta
import ia
import montagem
import quadros
import rede
import rotina
import simulacao
import verificacao

AGORA = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
FONTE = {"nome": "Teste", "sites": ["exemplo.com"], "texto": "completo", "so_ia": True, "peso": 1, "ignorar_caminhos": []}
TEXTO = ("A empresa Acme anunciou nesta terça que o assistente Zeta vai deixar de guardar conversas por 90 dias. "
         "A mudança vale para contas pagas e começa em março. Quem usa a versão grátis continua com a regra antiga. ") * 6
BOM = {"aconteceu": "A Acme informou que o Zeta não vai mais manter por 90 dias o que é conversado nas contas pagas. A regra nova começa em março. "
                    "As contas grátis ficam como estão, com o mesmo prazo que já valia para todo esse grupo de pessoas antes do anúncio feito pela empresa."}


def item(titulo="Acme muda regra do assistente de IA", texto=TEXTO, n=1, fonte="Teste", **mais):
    return {"titulo": titulo, "texto": texto, "link": f"https://exemplo.com/{n}", "data": AGORA - timedelta(hours=2), "fonte": fonte,
            "completo": True, "peso": 1, "so_ia": True, "uso": False, "so_modelos": False, "ignorar": [], **mais}


def edicao(n=4):
    return {"dia": "2026-12-30", "titulo_email": "Teste", "previa": "Prévia", "noticias": [
        {"titulo": f"Notícia {i}", **BOM, "fontes": [{"nome": "Teste", "link": f"https://exemplo.com/{i}", "data": "30/12"}]} for i in range(n)]}


def provas(**mudanca):
    trechos = ["o assistente Zeta vai deixar de guardar conversas por 90 dias", "A mudança vale para contas pagas e começa em março", "Quem usa a versão grátis continua com a regra antiga"]
    return [{"frase": f, "prova": p, "situacao": "confirma", **mudanca} for f, p in zip(verificacao.frases_de(BOM["aconteceu"]), trechos)]


class ModeloFalso:
    def __init__(self, resumo=BOM, revisao=None):
        self.resumo, self.revisao, self.pedidos, self.notas = resumo, revisao, 0, {}

    def escolher(self, itens):
        return [3] * len(itens)

    def resumir(self, item, correcao=None):
        self.pedidos += 1
        return dict(self.resumo)

    def revisar(self, item, frases, de_novo=False):
        return [p for p in self.revisao or provas() if p["frase"] in frases]


def servir(teste, respostas):
    """Servidor de mentira. `respostas` devolve (código, corpo) para (método, caminho, corpo)."""
    teste.pedidos = []

    class Servidor(BaseHTTPRequestHandler):
        def tratar(self):
            tamanho = int(self.headers.get("Content-Length") or 0)
            corpo = json.loads(self.rfile.read(tamanho)) if tamanho else None
            teste.pedidos.append((self.command, self.path.split("?")[0], corpo))
            codigo, volta = respostas(self.command, self.path.split("?")[0], corpo)
            self.send_response(codigo)
            self.end_headers()
            if codigo != 204:
                self.wfile.write(json.dumps(volta).encode())

        do_GET = do_POST = do_PUT = tratar

        def log_message(self, *args):
            pass

    servidor = HTTPServer(("127.0.0.1", 0), Servidor)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    teste.addCleanup(servidor.server_close)
    teste.addCleanup(servidor.shutdown)
    return f"http://127.0.0.1:{servidor.server_port}"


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

    def test_jogo_fica_de_fora(self):
        for titulo in ("Rival chinês do DLSS chega com upscaling por IA", "IA cria jogos sozinha", "Placa de vídeo nova usa IA"):
            self.assertFalse(coleta.serve(item(titulo=titulo)), titulo)
        self.assertTrue(coleta.serve(item()))

    def test_reconhece_lancamento_de_modelo(self):
        def item(titulo):
            return {"titulo": titulo, "texto": "O modelo chegou.", "so_ia": False}
        for titulo in ("DeepSeek lança modelo aberto para programar", "Alibaba apresenta o Qwen 4", "Novo modelo de IA da Naver chega ao Brasil"):
            self.assertEqual((coleta.assunto(item(titulo)), coleta.prazo(item(titulo), 48)), ("Modelos", 72), titulo)
        for titulo in ("Hacker invade Google e rouba código do Gemini 4", "Meta lança novos óculos", "Gemini 4 erra conta simples"):
            self.assertNotEqual(coleta.assunto(item(titulo)), "Modelos", titulo)

    def test_inovacao_completa_a_edicao(self):
        comum = dict(so_ia=False, texto="Uma equipe mostrou o equipamento em um laboratório. " * 40)
        robo = item("Cientistas criam robô que colhe morangos", n=8, **comum)
        self.assertTrue(coleta.serve(robo))
        self.assertFalse(coleta.serve(item("Drone militar usa nova tecnologia na guerra", n=9, **comum)))
        self.assertFalse(coleta.serve(item("Veja a previsão do tempo", n=9, **comum)))
        pronta, = coleta.candidatas([robo], set(), AGORA)
        self.assertEqual(coleta.assunto(pronta), "Inovação")
        self.assertFalse(coleta.e_inovacao(item("Robô com inteligência artificial colhe morangos", n=9, **comum)))

    def test_nao_repete_edicao_anterior_nem_usa_texto_curto(self):
        self.assertEqual(coleta.candidatas([item()], {"https://exemplo.com/1"}, AGORA), [])
        self.assertEqual(coleta.candidatas([item(texto="Curto.")], set(), AGORA), [])
        self.assertEqual(len(coleta.candidatas([item()], set(), AGORA)), 1)


class Verificacao(unittest.TestCase):
    def recusa(self, **mudanca):
        return " | ".join(verificacao.conferir({**BOM, **mudanca}, item()))

    def test_aceita_texto_fiel(self):
        self.assertEqual(verificacao.conferir(BOM, item()), [])

    def test_recusa_invencao(self):
        mais = lambda frase: self.recusa(aconteceu=BOM["aconteceu"] + " " + frase)
        self.assertIn("números", mais("São 45 dias."))
        self.assertIn("números", mais("São vinte dias."))
        self.assertIn("unidade", mais("Valia por 90 anos."))
        self.assertIn("nomes", mais("A regra segue a Microsoft."))
        self.assertIn("nomes", mais("Microsoft fez igual."))
        self.assertIn("nomes", mais("A regra segue a Zeta Acme."))
        self.assertIn("data", mais("A regra chega em abril."))
        self.assertIn("quantidade", mais("A maioria vai gostar."))
        self.assertIn("hoje", mais("A regra vale hoje."))
        self.assertIn("citação", mais("A empresa falou em “mais respeito”."))
        self.assertIn("fala do texto", mais("O texto não indica mudança prática."))
        self.assertIn("diga quais", mais("Não se sabe se os episódios têm o mesmo autor."))
        self.assertIn("link", mais("Veja em https://mal.com agora."))
        self.assertIn("copiado", self.recusa(aconteceu="A empresa Acme anunciou nesta terça que o assistente Zeta vai deixar de guardar conversas por 90 dias. Isso começa em março, só nas contas pagas."))
        self.assertIn("português", self.recusa(aconteceu="The company said that the assistant is going to stop keeping the chats of the paid accounts for this period of time and it starts soon."))
        self.assertIn("formato", " ".join(verificacao.conferir({"outro": "x"}, item())))

    def test_aceita_numero_por_extenso_e_citacao_real(self):
        fonte = item(texto=TEXTO + " São três regras e R$ 1,5 milhão. O chefe falou em “regra mais clara”.")
        for frase in ("São 3 regras.", "O gasto é de R$ 1,5 milhão.", "O chefe pediu “regra mais clara”."):
            self.assertEqual(verificacao.conferir({**BOM, "aconteceu": BOM["aconteceu"] + " " + frase}, fonte), [], frase)
        self.assertNotEqual(verificacao.conferir({**BOM, "aconteceu": BOM["aconteceu"] + " O gasto é de R$ 15 milhões."}, fonte), [])

    def test_revisao_so_passa_com_prova_real(self):
        confere = lambda revisao, resumo=BOM, i=None: " ".join(verificacao.conferir_revisao(revisao, resumo, i or item()))
        self.assertEqual(confere(provas()), "")
        self.assertIn("não está na fonte", confere(provas(prova="A empresa vai demitir metade dos funcionários", situacao="confirma")))
        self.assertIn("não confirma", confere(provas(situacao="nao_diz")))
        self.assertIn("número", confere(provas(prova="A mudança vale para contas pagas e começa em março", situacao="confirma")))
        self.assertIn("não cobriu", confere(provas()[:-1]))

    def test_mantem_quem_disse_e_a_negacao(self):
        fonte = item(texto="Segundo a consultoria Sigma, o robô da Beta copiou respostas. A Beta não vai mudar o robô.")
        def testa(frase, prova):
            resumo = {"aconteceu": frase}
            return " ".join(verificacao.conferir_revisao([{"frase": frase, "prova": prova, "situacao": "confirma"}], resumo, fonte))
        quem = "Segundo a consultoria Sigma, o robô da Beta copiou respostas"
        self.assertIn("atribui", testa("O robô da Beta copiou respostas.", quem))
        self.assertEqual("", testa("A Sigma diz que o robô da Beta copiou respostas.", quem))
        self.assertIn("nega", testa("A Beta vai mudar o robô.", "A Beta não vai mudar o robô"))

    def test_confere_a_traducao(self):
        original = {"titulo": "Acme releases Zeta 2.5 model", "texto": "Acme released Zeta 2.5 on Monday. It cost $5 billion and has 12,000 users, two of them in South Korea. Ana Lima did not say when it ends."}
        certa = {"titulo": "Acme lança o modelo Zeta 2.5", "texto": "A Acme lançou o Zeta 2.5 na segunda-feira. Ele custou US$ 5 bilhões e tem 12 mil usuários, dois deles na Coreia do Sul. Ana Lima não disse quando ele acaba."}
        self.assertEqual(verificacao.conferir_traducao(certa, original), [])
        for de, para in (("5 bilhões", "5 milhões"), ("12 mil", "12"), ("US$", "R$"), ("2.5 na", "2.6 na")):
            self.assertTrue(verificacao.conferir_traducao({**certa, "texto": certa["texto"].replace(de, para)}, original), para)
        self.assertTrue(verificacao.conferir_traducao({**certa, "titulo": "Acme lança na Rússia o modelo Zeta 2.5"}, original))
        for de, para in (("Ana Lima", "Ana Souza"), ("na Coreia", "na Rússia")):  # o nome trocado vira minúscula, e a frase que o usar é recusada
            modelo = ModeloFalso()
            modelo.traduzir = lambda *_: {**certa, "texto": certa["texto"].replace(de, para)}
            lida = item(**original)
            self.assertTrue(rotina.traduzir(modelo, lida, []))
            nome = para.split()[1]
            self.assertIn(nome.lower(), lida["texto"])
            self.assertTrue(verificacao.nomes_de_fora(f"A Acme falou com {nome}.", lida["titulo"] + "\n" + lida["texto"]))
        ki = {"titulo": "Zeta", "texto": "It handles 8K images and 1,000,000 files."}
        self.assertEqual(verificacao.grandezas("Lida com imagens 8K e 1.000.000 de arquivos."), verificacao.grandezas(ki["texto"], True))
        self.assertTrue(verificacao.conferir_traducao({**certa, "texto": "A Acme lançou o Zeta 2.5."}, original))

    def test_a_frase_tambem_precisa_de_prova_em_ingles(self):
        original = {"titulo": "Zeta", "texto": "Ana Lima did not say when it ends. Acme may release two models. It has 12,000 users."}
        def testa(frase, prova):
            return verificacao.falha_no_original({"frase": frase, "prova": prova, "situacao": "confirma"}, original)
        self.assertIsNone(testa("Ana Lima não disse quando acaba.", "Ana Lima did not say when it ends"))
        self.assertIsNone(testa("O Zeta tem 12 mil usuários.", "It has 12,000 users"))
        self.assertIsNone(testa("A Acme pode lançar 2 modelos.", "Acme may release two models"))
        self.assertIsNotNone(testa("Ana Lima disse quando acaba.", "Ana Lima did not say when it ends"))
        self.assertIsNotNone(testa("A Acme lançou 2 modelos.", "Acme may release two models"))
        self.assertIsNotNone(testa("O Zeta tem 13 mil usuários.", "It has 12,000 users"))
        self.assertIsNotNone(testa("O Zeta é o melhor.", "Zeta is the best model"))

    def test_resta_saber_e_o_mesmo_que_nao_se_sabe(self):
        prova = "Resta saber como a empresa vai lidar com as cotas de uso gratuito"
        item = {"titulo": "Teste", "texto": prova + "."}
        def testa(frase):
            return verificacao.falha({"frase": frase, "prova": prova, "situacao": "confirma"}, item)
        self.assertIsNone(testa("Não se sabe como a empresa vai tratar os limites gratuitos."))
        self.assertEqual(testa("A empresa vai tratar os limites gratuitos."), verificacao.NEGA)

    def test_conferencia_final_compara_com_o_feed(self):
        itens = [item(titulo=f"Notícia {n}", n=n) for n in range(3)]
        certa = edicao(3)
        self.assertEqual(verificacao.conferir_edicao(certa, itens, 3, rotina.data_curta), [])
        for campo, novo in (("link", "https://exemplo.com/9"), ("nome", "Outro"), ("data", "29/12")):
            errada = edicao(3)
            errada["noticias"][1]["fontes"][0][campo] = novo
            self.assertTrue(verificacao.conferir_edicao(errada, itens, 3, rotina.data_curta), campo)
        certa["noticias"][0]["titulo"] = "Título mudado"
        self.assertTrue(verificacao.conferir_edicao(certa, itens, 3, rotina.data_curta))
        modelo = montagem.MODELO.read_text(encoding="utf-8")
        pagina = montagem.montar(edicao(3))
        confere = lambda extra="": " ".join(verificacao.conferir_pagina(pagina + extra, modelo, edicao(3), montagem.imagens()))
        self.assertEqual(confere(), "")
        self.assertIn("link", confere('<a href="https://mal.com">'))
        for extra in ('<img src="https://exemplo.com/foto.jpg">', "<img src='https://thyfani.com.br/assets/outra.png'>", '<td style="background:url(https://mal.com/x.png)">', '<img src="https://thyfani.com.br.mal.com/assets/newsletter-geral.png">'):
            self.assertIn("imagem", confere(extra), extra)

    def test_tira_o_resumo_pronto_do_veiculo(self):
        self.assertEqual(coleta.limpar("<p>Resumo IA</p><p>Frase pronta.</p><p>Gerado com IA e revisado pela redação</p><p>Reportagem.</p>"), "Reportagem.")


class Fluxo(unittest.TestCase):
    def itens(self, n):
        return [item(n=i, fonte=f"F{i}", nota=1.0, confirmada_por=[]) for i in range(n)]

    def deixa_repetir(self):
        """As notícias destes testes têm o mesmo texto. Aqui o que se testa é outra coisa."""
        original, verificacao.repetida = verificacao.repetida, lambda frase, ditas: None
        self.addCleanup(setattr, verificacao, "repetida", original)

    def test_titulos_links_e_datas_vem_do_feed(self):
        self.deixa_repetir()
        self.addCleanup(setattr, rotina, "POR_NOME", rotina.POR_NOME)
        rotina.POR_NOME = 9
        pronta = rotina.produzir(ModeloFalso(), self.itens(5), AGORA, [], [])
        self.assertEqual([n["fontes"][0]["link"] for n in pronta["noticias"]], [f"https://exemplo.com/{i}" for i in range(5)])
        self.assertEqual((pronta["noticias"][0]["titulo"], pronta["noticias"][0]["fontes"][0]["data"]), ("Acme muda regra do assistente de IA", "30/12"))

    def test_traduz_guarda_o_original_e_so_leva_um_jeito_de_usar(self):
        self.deixa_repetir()
        self.addCleanup(setattr, rotina, "POR_NOME", rotina.POR_NOME)
        rotina.POR_NOME = 9
        self.addCleanup(setattr, verificacao, "conferir_traducao", verificacao.conferir_traducao)
        verificacao.conferir_traducao = lambda traducao, original: []
        self.addCleanup(setattr, verificacao, "falha_no_original", verificacao.falha_no_original)
        verificacao.falha_no_original = lambda r, original: None
        modelo = ModeloFalso()
        modelo.traduzir = lambda item, correcao=None: {"titulo": "Acme muda regra do assistente de IA", "texto": TEXTO}
        usos = [item(n=20 + i, fonte=f"U{i}", titulo=f"Acme rule {i}", idioma="en", uso=True, nota=9.0, confirmada_por=[]) for i in range(3)]
        achadas = []
        pronta = rotina.produzir(modelo, usos + self.itens(8), AGORA, [], achadas)
        self.assertEqual([n["assunto"] == "Jeitos de usar" for n in pronta["noticias"]], [False] * 5 + [True])
        self.assertEqual((pronta["noticias"][-1]["titulo"], pronta["noticias"][-1]["fontes"][0]["link"]), ("Acme muda regra do assistente de IA", usos[0]["link"]))
        self.assertEqual(usos[0]["original"]["titulo"], "Acme rule 0")
        self.assertIn("original", achadas[-1]["frases"][0])
        self.assertEqual(verificacao.conferir_edicao(pronta, usos + self.itens(8), 4, rotina.data_curta), [])

    def test_nao_volta_historia_de_outro_dia(self):
        antes = {"2026-12-29": ["https://outro.com/x", "newsletter-lei.png", "Hacker invade nuvem do Google e rouba código do Gemini"]}
        ditas = rotina.ja_ditas(antes)
        self.assertEqual(len(ditas), 1)  # link e desenho não são frases
        lista = self.itens(4) + [item(n=9, fonte="F9", titulo="Hacker invade Google e rouba código do Gemini", nota=9.0, confirmada_por=[])]
        self.deixa_repetir()
        vistos = []
        modelo = ModeloFalso()
        original = modelo.escolher
        modelo.escolher = lambda itens: vistos.extend(i["titulo"] for i in itens) or original(itens)
        rotina.produzir(modelo, lista, AGORA, [], [], ditas)
        self.assertEqual(len(vistos), 4)
        self.assertNotIn(lista[-1]["titulo"], vistos)

    def test_inovacao_vem_depois_e_no_maximo_duas(self):
        self.deixa_repetir()
        self.addCleanup(setattr, rotina, "POR_NOME", rotina.POR_NOME)
        rotina.POR_NOME = 9
        itens = [{**i, "inovacao": n < 4, "nota": 9.0 if n < 4 else 1.0} for n, i in enumerate(self.itens(7))]
        pronta = rotina.produzir(ModeloFalso(), itens, AGORA, [], [])
        self.assertEqual([n["assunto"] == "Inovação" for n in pronta["noticias"]], [False] * 3 + [True] * 2)

    def test_dia_fraco_da_segunda_chance_sem_afrouxar(self):
        class Teimoso(ModeloFalso):
            vezes, alvo, falhas = None, "", 0

            def resumir(self, item, correcao=None):
                self.vezes = self.vezes or {}
                self.vezes[item["link"]] = n = self.vezes.get(item["link"], 0) + 1
                ruim = item["link"] == self.alvo and n <= self.falhas
                return {**BOM, "aconteceu": BOM["aconteceu"].replace("90", "80")} if ruim else dict(BOM)

        def rodar(quantas, falhas):
            itens, modelo = self.itens(quantas), Teimoso()
            modelo.alvo, modelo.falhas = itens[1]["link"], falhas
            pronta = rotina.produzir(modelo, itens, AGORA, [], [])
            return pronta and len(pronta["noticias"]), modelo.vezes[modelo.alvo]
        self.deixa_repetir()
        self.addCleanup(setattr, rotina, "POR_NOME", rotina.POR_NOME)
        rotina.POR_NOME = 9
        self.assertEqual(rodar(4, 4), (4, 5))
        self.assertEqual(rodar(4, 99), (None, 8))
        self.assertEqual(rodar(5, 99), (4, 4))  # com quatro boas, não gasta a segunda rodada

    def test_quadro_com_defeito_nao_derruba_as_noticias(self):
        self.deixa_repetir()
        self.addCleanup(setattr, rotina, "POR_NOME", rotina.POR_NOME)
        rotina.POR_NOME = 9
        quadro = {"tipo": "Curiosidade", "titulo": "Um título", "texto": "Um texto.", "fonte": {"nome": "Wikipédia", "link": "https://exemplo.com/quadro"}}
        original = verificacao.conferir_pagina
        self.addCleanup(setattr, verificacao, "conferir_pagina", original)
        verificacao.conferir_pagina = lambda pagina, modelo, e, imagens: ["link desconhecido"] if e["quadros"] else original(pagina, modelo, e, imagens)
        provas_do_dia = [{"titulo": "Curiosidade", "link": "https://exemplo.com/quadro", "frases": []}]
        pronta, pagina = rotina.fechar(ModeloFalso(), self.itens(4), AGORA, [], provas_do_dia, {}, lambda: [quadro])
        self.assertEqual((len(pronta["noticias"]), pronta["quadros"], len(provas_do_dia)), (4, [], 4))
        self.assertNotIn("exemplo.com/quadro", pagina)

    def test_tempo_que_muda_de_sentido(self):
        for frase in ("lançado no início deste mês", "saiu na semana passada", "chega no mês que vem"):
            self.assertTrue(verificacao.RELATIVO.search(verificacao.sem_acento(frase)), frase)
        self.assertFalse(verificacao.RELATIVO.search("custa 10 por mes"))

    def test_sem_edicao_com_poucas_noticias_ou_reprovadas(self):
        self.assertIsNone(rotina.produzir(ModeloFalso(), self.itens(2), AGORA, [], []))
        self.assertIsNone(rotina.produzir(ModeloFalso(revisao=provas(situacao="nao_diz")), self.itens(6), AGORA, [], []))
        modelo = ModeloFalso({"aconteceu": BOM["aconteceu"].replace("90", "45")})  # erro na abertura: não dá para cortar
        self.assertIsNone(rotina.produzir(modelo, self.itens(4), AGORA, [], []))
        self.assertEqual(modelo.pedidos, 32)  # quatro tentativas para cada uma, em duas rodadas

    def test_pede_de_novo_so_a_prova(self):
        class Distraido(ModeloFalso):
            def revisar(self, item, frases, de_novo=False):
                self.leituras = getattr(self, "leituras", []) + [(len(frases), de_novo)]
                certas = super().revisar(item, frases)
                return certas if de_novo else [{**certas[0], "prova": certas[0]["frase"]}, *certas[1:]]
        modelo, registro = Distraido(), []
        resumo, achadas = rotina.escrever(modelo, item(), registro)
        self.assertEqual((resumo, modelo.pedidos, modelo.leituras), (BOM, 1, [(3, False), (1, True)]))
        self.assertTrue(all(verificacao.prova_existe(p["prova"], item()) for p in achadas))

    def test_corta_so_a_frase_ruim(self):
        extra = "A empresa Acme fica em Marte desde 1999."
        com_extra = {"aconteceu": BOM["aconteceu"] + " " + extra}
        registro = []
        resumo, achadas = rotina.escrever(ModeloFalso(com_extra), item(), registro)
        self.assertEqual(resumo, BOM)
        self.assertEqual(registro[0]["cortadas"], [extra])
        self.assertEqual(len(achadas), 3)

    def test_nao_corta_o_que_mudaria_a_noticia(self):
        a, b, c, d = "A Acme mudou a regra.", "O prazo é de 90 dias.", "A regra vale em março.", "A assinatura custa 5 reais."
        self.assertEqual(verificacao.cortar([a, b, c, d], {3}), [0, 1, 2])
        self.assertIsNone(verificacao.cortar([a, b, c, d], {0}))
        self.assertIsNone(verificacao.cortar([a, b, c], {2}))
        self.assertIsNone(verificacao.cortar([a, b, c, "Segundo a Acme, o plano muda."], {3}))
        self.assertIsNone(verificacao.cortar([a, b, c, "A Acme não confirmou o preço."], {3}))
        # A frase seguinte começa com "Ela" e perderia o sentido: sai junto.
        self.assertEqual(verificacao.cortar([a, b, c, d, "Ela vale para todos."], {3}), [0, 1, 2])

    def test_data_de_publicacao_nao_vira_data_do_fato(self):
        fonte = ("A Acme reuniu sete lideranças para discutir tendências de trabalho. O material foi publicado no site da Acme em 16 de dezembro. "
                 "A função foi descoberta pelo portal Beta nesta terça-feira (29), durante uma análise do código.")
        errada = verificacao.data_de_outro_fato
        self.assertTrue(errada("A Acme reuniu sete lideranças em 16 de dezembro para discutir tendências de trabalho.", fonte))
        self.assertIsNone(errada("O material foi publicado pela Acme em 16 de dezembro.", fonte))
        self.assertIsNone(errada("O portal Beta descobriu a função na terça-feira (29) ao analisar o código.", fonte))

    def test_data_certa_em_frase_com_dois_fatos(self):
        fonte = "Segundo a companhia, o ataque ocorreu nos dias 24 e 25 de dezembro de 2026. A Acme divulgou o relatório em 16 de dezembro."
        errada = verificacao.data_de_outro_fato
        self.assertIsNone(errada("A Beta afirmou que o ataque ocorreu em 24 e 25 de dezembro de 2026 e que não há sinais de adulteração.", fonte))
        # Só o nome da empresa em comum não basta.
        self.assertTrue(errada("A Acme demitiu em 16 de dezembro.", fonte))

    def test_nao_repete_fato_de_outra_noticia(self):
        ditas = ["Um hacker não identificado invadiu um ambiente de testes na nuvem do Google e roubou código de 2 modelos Gemini."]
        self.assertTrue(verificacao.repetida("O Google revelou o roubo de código de 2 modelos de IA da família Gemini.", ditas))
        invasao = ["A Anthropic, desenvolvedora do Claude, identificou e impediu tentativas de invasão aos seus sistemas."]
        self.assertTrue(verificacao.repetida("A Reuters informou, citando pessoa familiarizada, que a Anthropic detectou e frustrou invasões.", invasao))
        self.assertIsNone(verificacao.repetida("A Anthropic suspendeu o acesso de funcionários da SpaceX.", invasao))
        self.assertIsNone(verificacao.repetida("O Google desenvolve um modo do Gemini que roda no celular.", ditas))
        registro = []
        resumo, _ = rotina.escrever(ModeloFalso(), item(), registro, ditas=verificacao.frases_de(BOM["aconteceu"]))
        self.assertIsNone(resumo)
        self.assertIn("repete um fato", " ".join(registro[-1]["problemas"]))

    def test_no_maximo_duas_noticias_da_mesma_empresa(self):
        itens = [item(titulo=f"Zeta muda a regra número {n}", n=n, fonte=f"F{n}", nota=1.0, confirmada_por=[]) for n in range(5)]
        self.deixa_repetir()
        self.assertIsNone(rotina.produzir(ModeloFalso(), itens, AGORA, [], []))  # só duas entram, e o mínimo é quatro

    def test_e_sim_nao_muda_o_sentido(self):
        prova = "os autores não demonstraram que a Meta os escolheu por licença, em vez de se basear em desempenho"
        fonte = item(texto=prova)
        testa = lambda frase: verificacao.falha({"frase": frase, "prova": prova, "situacao": "confirma"}, fonte)
        self.assertIn("e sim", testa("Os autores não mostraram que a Meta os escolheu por licença, e sim por desempenho."))
        self.assertIsNone(testa("Os autores não provaram que a licença foi o motivo da escolha da Meta."))

    def test_a_correcao_mostra_o_trecho_da_fonte(self):
        fonte = item(texto="A Beta reconheceu que o código era amplo e que não coletou as senhas.")
        frase = "A Beta reconheceu que o código era amplo."
        problema, = verificacao.conferir_revisao([{"frase": frase, "prova": fonte["texto"], "situacao": "confirma"}], {"aconteceu": frase}, fonte)
        self.assertIn("não coletou as senhas", problema)

    def test_corte_nao_deixa_nome_sem_apresentacao(self):
        frases = ["Um juiz negou o pedido contra a Meta.", "O juiz William Orrick decidiu em Oakland.", "A ação é de julho.", "A Meta tem 8 mil pessoas.", "Orrick falou em prova fraca."]
        self.assertIsNone(verificacao.cortar(frases, {1}))
        self.assertEqual(verificacao.cortar(frases[:4], {1}), [0, 2, 3])

    def test_quem_escreve_nao_ve_a_noticia(self):
        mensagens = []
        modelo = ia.IA({"preco": [0, 0]}, "x")
        modelo.perguntar = lambda nome, mensagem, esquema, maximo: mensagens.append((nome, mensagem)) or {c: "nota" for c in esquema["properties"]}
        modelo.resumir(item())
        modelo.resumir(item(), ["erro"])
        self.assertEqual([n for n, _ in mensagens], ["fatos", "resumo", "resumo"])
        self.assertIn(TEXTO, mensagens[0][1])
        self.assertNotIn("guardar conversas", mensagens[1][1])

    def test_a_prova_errada_duas_vezes_recusa(self):
        errada = provas(prova="Isto não está na notícia de jeito nenhum")
        self.assertEqual(rotina.escrever(ModeloFalso(revisao=errada), item(), []), (None, []))


class Pagina(unittest.TestCase):
    def test_monta_de_tres_a_cinco_e_neutraliza_codigo(self):
        for n in (3, 4, 5):
            e = edicao(n)
            e["noticias"][0] = {**e["noticias"][0], "titulo": "<script>{{ unsubscribe }}</script>"}
            pagina = montagem.montar(e)
            self.assertNotIn("<script", pagina)
            self.assertNotIn("Também nesta edição", pagina)
            for noticia in e["noticias"][1:]:
                self.assertEqual(pagina.count(noticia["titulo"]), 1)
            self.assertEqual(pagina.count("{{"), 2)
            self.assertEqual(pagina.count("<table"), pagina.count("</table>"))
        with self.assertRaises(ValueError):
            montagem.link("javascript:alert(1)")


class Ilustracoes(unittest.TestCase):
    def test_uma_imagem_leve_na_manchete_com_reserva(self):
        for assunto, arquivo in (("Privacidade", "privacidade"), ("Assunto novo", "geral")):
            e = edicao(4)
            for n in e["noticias"]:
                n["assunto"] = assunto
            pagina = montagem.montar(e)
            self.assertEqual(sum(pagina.count(u) for u in montagem.imagens()), 1)
            self.assertRegex(pagina, rf'<img src="https://thyfani.com.br/assets/newsletter-{arquivo}.png" width="680" alt="Ilustração [^"]+"')
        self.assertEqual(len(montagem.imagens()), 17)
        for endereco in montagem.imagens():
            arquivo = montagem.MODELO.parent.parent / "assets" / endereco.rsplit("/", 1)[1]
            self.assertLess(arquivo.stat().st_size, 100_000, arquivo.name)

    def test_todo_assunto_reveza_dois_desenhos(self):
        for assunto in [nome for nome, _ in coleta.ASSUNTOS] + ["Mercado", "Inovação", "Jeitos de usar"]:
            a, b = (arquivo for arquivo, _ in montagem.ILUSTRACOES[assunto])
            escolhe = lambda historico: montagem.proxima_ilustracao(assunto, historico)
            self.assertEqual((escolhe({}), escolhe({"2027-01-01": ["https://exemplo.com/1", a]})), (a, b))
            self.assertEqual(escolhe({"2027-01-02": [b], "2027-01-01": [a], "2027-01-03": ["newsletter-outra.png"]}), a)
            e = {**edicao(4), "ilustracao": b}
            e["noticias"][0]["assunto"] = assunto
            self.assertIn(b, montagem.montar(e))


class Fornecedor(unittest.TestCase):
    def test_simulacao_inteira(self):
        registro, achadas = [], []
        pronta, pagina = rotina.fechar(simulacao.abrir(), simulacao.itens(AGORA), AGORA, registro, achadas, {})
        titulos = " ".join(n["titulo"] for n in pronta["noticias"])
        self.assertEqual(len(pronta["noticias"]), 4)
        self.assertNotIn("Ômega", titulos)  # número e nome inventados nas duas tentativas
        self.assertEqual(len(achadas), 4)
        self.assertNotIn("5 bilhões", pagina)

    def test_todos_os_fornecedores(self):
        config = json.loads(ia.CONFIG.read_text(encoding="utf-8"))
        self.assertIn(config["usar"], config["fornecedores"])
        volta = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"n1": 3})}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}
        for nome, c in config["fornecedores"].items():
            api = servir(self, lambda *_: (200, volta))
            modelo = ia.IA({**c, "endereco": api}, "chave-falsa")
            self.assertEqual(modelo.escolher([item()]), [3])
            (_, caminho, corpo), = self.pedidos
            self.assertEqual((caminho, corpo["model"], corpo["response_format"]["type"]), ("/chat/completions", c["modelo"], c["formato"]), nome)
            self.assertGreater(modelo.custo(), 0)
            self.assertTrue(c["endereco"].startswith("https://"))
            self.assertRegex(c["chave"], r"^[A-Z_]+$")  # nome do segredo, nunca a chave

    def test_recusa_resposta_fora_do_formato_e_nao_mostra_a_chave(self):
        c = json.loads(ia.CONFIG.read_text(encoding="utf-8"))["fornecedores"]["deepseek"]
        for conteudo in ("", "oi", '{"n1": 9}', '{"n1": 3, "x": 1}'):
            api = servir(self, lambda *_: (200, {"choices": [{"finish_reason": "stop", "message": {"content": conteudo}}]}))
            with self.assertRaises(ValueError):
                ia.IA({**c, "endereco": api}, "chave-falsa").escolher([item()])
        api = servir(self, lambda *_: (401, {"erro": "chave-falsa"}))
        with self.assertRaises(rede.Falha) as erro:
            ia.IA({**c, "endereco": api}, "chave-falsa").escolher([item()])
        self.assertNotIn("chave-falsa", str(erro.exception))

    def test_sem_credito_para_tudo(self):
        c = json.loads(ia.CONFIG.read_text(encoding="utf-8"))["fornecedores"]["deepseek"]
        respostas = [(200, {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({f"n{n}": 3 for n in range(1, 6)})}}]})]
        api = servir(self, lambda *_: respostas.pop() if respostas else (402, {}))  # o crédito acaba no meio da edição
        with self.assertRaisesRegex(rede.Falha, "sem crédito"):
            rotina.fechar(ia.IA({**c, "endereco": api}, "chave-falsa"), simulacao.itens(AGORA), AGORA, [], [], {})
        self.assertEqual(len(self.pedidos), 2)


class Aprovacao(unittest.TestCase):
    def resposta(self, estado="approved", comentario="", quem="thyfani", ambiente=aprovacao.AMBIENTE):
        return {"state": estado, "comment": comentario, "user": {"login": quem}, "environments": [{"name": ambiente}]}

    def decidir(self, *respostas):
        return aprovacao.decisao("Thyfani/site", 1, "t", servir(self, lambda *_: (200, list(respostas))))

    def test_so_vale_a_resposta_de_quem_e_dono(self):
        self.assertEqual(self.decidir(self.resposta()), ("approved", ""))
        self.assertIsNone(self.decidir())  # ambiente sem proteção não deixa registro, então não envia
        self.assertIsNone(self.decidir(self.resposta(quem="outra-conta")))
        self.assertIsNone(self.decidir(self.resposta(ambiente="outro")))
        self.assertEqual(self.decidir(self.resposta(), self.resposta("rejected", "número errado"))[0], "rejected")

    def test_conta_as_seguidas_sem_correcao(self):
        por_rodada = {4: [self.resposta()], 3: [], 2: [self.resposta(comentario="ok")], 1: [self.resposta(comentario="troquei a data")], 0: [self.resposta()]}

        def github(metodo, caminho, corpo):
            if caminho.endswith("/approvals"):
                return 200, por_rodada[int(caminho.split("/")[-2])]
            return 200, {"workflow_runs": [{"id": n, "created_at": f"2027-01-0{n + 1}T08:00:00Z"} for n in por_rodada]}
        linhas = aprovacao.historico("thyfani/site", "t", "2027-01-01", servir(self, github))
        self.assertEqual(aprovacao.sequencia(linhas), 2)
        self.assertEqual(linhas[2]["comentario"], "troquei a data")

    def test_vem_no_modo_com_aprovacao(self):
        self.assertIn(aprovacao.configuracao()["modo"], ("rascunho", "automatico"))


class Brevo(unittest.TestCase):
    def setUp(self):
        self.existentes, self.estado, self.listas, self.pessoas, self.codigo = [], "draft", [3], 12, 201
        self.api = servir(self, self.brevo)

    def brevo(self, metodo, caminho, corpo):
        if metodo == "GET" and caminho == "/emailCampaigns":
            return 200, {"campaigns": [{"id": 7, "name": n} for n in self.existentes]}
        if metodo == "GET" and caminho.startswith("/emailCampaigns/"):
            return 200, {"status": self.estado, "recipients": {"lists": self.listas}}
        if metodo == "GET":
            return 200, {"totalSubscribers": 0, "uniqueSubscribers": self.pessoas}
        return (204, None) if metodo == "PUT" or caminho.endswith("/sendNow") else (self.codigo, {"id": 7})

    def enviados(self):
        return [p for m, p, _ in self.pedidos if m == "POST"]

    def enviar(self, modo="rascunho", aprovada=("approved", ""), dia="2026-12-30", hoje="2026-12-30"):
        return brevo.enviar(dia, hoje, modo, aprovada, "chave-falsa", "3", 280, self.api)

    def test_cria_so_rascunho(self):
        self.assertEqual(brevo.criar_rascunho(edicao(), "chave-falsa", "3", self.api), 7)
        self.assertEqual(self.enviados(), ["/emailCampaigns"])
        corpo = self.pedidos[-1][2]
        self.assertNotIn("scheduledAt", corpo)
        self.assertEqual(corpo["recipients"], {"listIds": [3]})

    def test_nao_duplica_nao_usa_simulacao_e_nao_mostra_a_chave(self):
        self.existentes, self.estado = ["Newsletter 2026-12-30"], "sent"
        with self.assertRaises(rede.Falha):
            brevo.criar_rascunho(edicao(), "chave-falsa", "3", self.api)
        self.existentes *= 2
        self.estado = "draft"
        with self.assertRaises(rede.Falha):
            brevo.criar_rascunho(edicao(), "chave-falsa", "3", self.api)
        with self.assertRaises(rede.Falha):
            brevo.criar_rascunho({**edicao(), "simulacao": True}, "chave-falsa", "3", self.api)
        self.assertEqual(self.enviados(), [])
        self.existentes, self.codigo = [], 401
        with self.assertRaises(rede.Falha) as erro:
            brevo.criar_rascunho(edicao(), "chave-falsa", "3", self.api)
        self.assertNotIn("chave-falsa", str(erro.exception))

    def test_refaz_o_rascunho_do_dia_sem_criar_outro(self):
        self.existentes = ["Newsletter 2026-12-30"]
        self.assertEqual(brevo.criar_rascunho(edicao(), "chave-falsa", "3", self.api), 7)
        self.assertEqual(self.enviados(), [])
        self.assertEqual([(m, p) for m, p, _ in self.pedidos if m == "PUT"], [("PUT", "/emailCampaigns/7")])

    def test_envia_so_com_aprovacao_ou_no_automatico(self):
        self.existentes = ["Newsletter 2026-12-30"]
        for aprovada in (None, ("rejected", "erro")):
            with self.assertRaises(rede.Falha):
                self.enviar(aprovada=aprovada)
        with self.assertRaises(rede.Falha):
            self.enviar(modo="automático", aprovada=None)
        self.assertEqual(self.pedidos, [])
        self.assertEqual(self.enviar(), 12)
        self.assertEqual(self.enviar("automatico", None), 12)
        self.assertEqual(self.enviados(), ["/emailCampaigns/7/sendNow"] * 2)

    def test_travas_do_envio(self):
        nome = ["Newsletter 2026-12-30"]
        casos = [dict(existentes=[]), dict(existentes=nome * 2), dict(existentes=nome, estado="sent"), dict(existentes=nome, listas=[4]),
                 dict(existentes=nome, pessoas=281), dict(existentes=nome, pessoas=0)]
        for caso in casos:
            self.setUp()
            vars(self).update(caso)
            with self.assertRaises(rede.Falha):
                self.enviar("automatico")
            self.assertEqual(self.enviados(), [], caso)
        with self.assertRaises(rede.Falha):
            self.enviar(hoje="2026-12-31")

    def test_aviso_leva_o_jornal_o_botao_e_as_provas(self):
        relatorio = {"provas": [{"titulo": "T", "link": "https://exemplo.com/1", "frases": provas()}]}
        html = brevo.email_de_aprovacao(edicao(), relatorio, "https://github.com/a/b/actions/runs/1", "2 de 30", "rascunho")
        for parte in ("actions/runs/1", "Aprovar ou recusar", "Na fonte: o assistente Zeta", "2 de 30"):
            self.assertIn(parte, html)
        self.assertNotIn("{{", html)


PAGINA = ("O Zeta é um programa que resume arquivos. Você pode anexar até 10 arquivos no mesmo pedido, como documentos e imagens. O recurso não está disponível no plano gratuito. "
          "O Zeta foi criado pela Acme em 1966. ") + "O resumo sai em poucos passos e pode ser copiado para outro lugar. " * 6


class Quadros(unittest.TestCase):
    dica = {"titulo": "Peça ao Zeta o resumo de vários arquivos", "texto": "Anexe até 10 arquivos no mesmo pedido e peça ao Zeta um resumo de tudo. Documentos e imagens servem. O recurso não existe no plano gratuito."}
    provas = ["O Zeta é um programa que resume arquivos", "Você pode anexar até 10 arquivos no mesmo pedido", "como documentos e imagens", "O recurso não está disponível no plano gratuito"]

    def modelo(self, respostas, situacao="confirma", frases=None):
        fila, ordem = list(respostas), frases or self.frases
        class Falso:
            quadro = lambda _, item, correcao=None: fila.pop(0)
            revisar = lambda _, item, frases, de_novo=False: [{"frase": f, "prova": self.provas[min(ordem.index(f), 3)], "situacao": situacao} for f in frases]
        return Falso()

    @property
    def frases(self):
        return [self.dica["titulo"], *verificacao.frases_de(self.dica["texto"])]

    def dados(self):
        return {"titulo": "Zeta", "texto": PAGINA, "link": "https://exemplo.com/zeta", "fonte": "Ajuda do Zeta", "idioma": "pt", "quadro": "Dica de IA"}

    def test_so_passa_o_quadro_com_prova(self):
        registro = []
        ruim = {**self.dica, "texto": self.dica["texto"].replace("10", "20")}
        quadro, provas = quadros.escrever(self.modelo([ruim, self.dica]), self.dados(), registro, None)
        self.assertEqual(quadro, self.dica)
        self.assertEqual((len(provas), bool(registro[0]["problemas"]), registro[1]["problemas"]), (4, True, []))
        for texto in (self.dica["texto"].replace("não existe", "existe"), self.dica["texto"] + " A Microsoft também usa."):
            self.assertIsNone(quadros.escrever(self.modelo([{**self.dica, "texto": texto}] * 4, frases=[self.dica["titulo"], *verificacao.frases_de(texto)]), self.dados(), [], None)[0])
        self.assertIsNone(quadros.escrever(self.modelo([self.dica] * 4, "nao_diz"), self.dados(), [], None)[0])

    def test_recusa_palavra_dificil_menos_quando_ela_e_o_assunto(self):
        quadro = {**self.dica, "texto": self.dica["texto"] + " O programa usa um script."}
        self.assertTrue(any("difíceis" in p for p in quadros.conferir(quadro, self.dados())))
        self.assertFalse(any("difíceis" in p for p in quadros.conferir(quadro, {**self.dados(), "titulo": "Scripts"})))

    def test_numero_nao_perde_o_cerca_de(self):
        perdeu = verificacao.perdeu_o_limite
        self.assertTrue(perdeu("A receita cresce 75%.", "crescimento de aproximadamente 75% na receita"))
        self.assertTrue(perdeu("Anexe 10 arquivos.", "você pode anexar até 10 arquivos"))
        self.assertTrue(perdeu("São 100 rodadas.", "mais de 100 rodadas"))
        self.assertFalse(perdeu("A receita cresce cerca de 75%.", "crescimento de aproximadamente 75% na receita"))
        self.assertFalse(perdeu("O valor passa de R$ 5 milhões.", "mais de R$ 5 milhões"))
        self.assertFalse(perdeu("São 6 partidas.", "um confronto de 6 partidas, mais 2 empates"))

    def test_tema_so_volta_depois_de_todos(self):
        lista = [{"titulo": t, "link": "https://exemplo.com/" + t} for t in "abcd"]
        usados, saiu = {}, []
        for dia in range(1, 9):
            tema = quadros.fila(lista, usados, ["c"])[0]
            usados[tema["link"]] = f"2027-01-0{dia}"
            saiu.append(tema["titulo"])
        self.assertEqual(saiu[0], "c")
        self.assertEqual(sorted(saiu[:4]), list("abcd"))
        self.assertEqual(saiu[:4], saiu[4:])

    def test_falha_num_tema_passa_para_o_proximo_e_nunca_derruba_a_edicao(self):
        antes = quadros.temas, quadros.baixar, quadros.escrever
        self.addCleanup(lambda: [setattr(quadros, n, v) for n, v in zip(("temas", "baixar", "escrever"), antes)])
        quadros.temas = lambda tipo, dados, avisos: [{**self.dados(), "titulo": t, "link": f"https://exemplo.com/{t}.md", "ler": f"https://exemplo.com/{t}.md"} for t in ("fora", "curto", "bom")]
        def baixar(endereco):
            if "fora" in endereco:
                raise OSError
            return "pouco" if "curto" in endereco else PAGINA
        quadros.baixar = baixar
        quadros.escrever = lambda modelo, item, registro, no_original: (self.dica, [])
        avisos, provas = [], []
        prontos = quadros.do_dia(None, AGORA.date(), {}, avisos, [], provas, None, None)
        self.assertEqual([q["fonte"]["link"] for q in prontos], ["https://exemplo.com/bom.md"] * 2)
        self.assertEqual((prontos[0]["tipo"], len(provas)), ("Dica de IA", 2))
        quadros.escrever = lambda *_: (None, [])
        self.assertEqual(quadros.do_dia(None, AGORA.date(), {}, avisos, [], [], None, None), [])

    def test_le_os_tres_tipos_de_pagina(self):
        wiki = json.dumps({"query": {"pages": {"1": {"extract": "Texto bom.\n\n== História ==\nMais texto.\n\n== Referências ==\nLixo"}}}})
        self.assertEqual(quadros.texto_da_pagina({"ler": quadros.WIKI + "w/api.php"}, wiki), "Texto bom.\nMais texto.")
        guia = "---\nlixo\n---\n# Guia\n### Um\nUm **texto** com [link](https://x.com).\n> aviso\n### Dois\nOutro"
        self.assertEqual(quadros.texto_da_pagina({"ler": "https://x.com/a.md", "secao": "### Um"}, guia), "Um texto com link.")
        self.assertEqual(quadros.texto_da_pagina({"ler": "https://x.com/a"}, "<p>menu</p><h1>Zeta</h1><p>Corpo</p>\n<p>Isso foi útil?</p>").split("\n")[0], "Corpo")
        self.assertEqual(quadros.texto_da_pagina({"ler": "https://x.com/a"}, "<p>sem título</p>"), "")

    def test_a_pagina_aceita_um_ou_dois_quadros_e_so_os_links_deles(self):
        modelo = montagem.MODELO.read_text(encoding="utf-8")
        um = {"tipo": "Dica de IA", **self.dica, "fonte": {"nome": "Ajuda do Zeta", "link": "https://exemplo.com/zeta"}}
        for lista in ([], [um], [um, um]):
            e = {**edicao(3), "quadros": lista}
            pagina = montagem.montar(e)
            self.assertEqual(pagina.count(">&#9632; Dica de IA<"), len(lista))
            self.assertEqual(verificacao.conferir_pagina(pagina, modelo, e, montagem.imagens()), [])
        nomes = [t for lista in json.loads(quadros.TEMAS.read_text(encoding="utf-8"))["verbetes"].values() for t in lista]
        for nome in nomes:  # acentos e parênteses mudam o endereço
            link = quadros.WIKI + "wiki/" + quadros.quote(nome.replace(" ", "_"))
            e = {**edicao(3), "quadros": [{**um, "fonte": {"nome": "Wikipédia", "link": link}}]}
            self.assertEqual(verificacao.conferir_pagina(montagem.montar(e), modelo, e, montagem.imagens()), [], nome)
        self.assertTrue(verificacao.conferir_pagina(pagina, modelo, edicao(3), montagem.imagens()))


if __name__ == "__main__":
    unittest.main()
