"""Lê os feeds, tira notícias repetidas e ordena as candidatas. Não usa IA."""
import html
import json
import re
import ssl
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

PASTA = Path(__file__).resolve().parent
LIMITE_FEED = 5_000_000
MINIMO_TEXTO = 1200  # com pouco texto, o modelo pequeno completa por conta própria
MAXIMO_TEXTO = 6000

FALA_DE_IA = re.compile(
    r"\bIA\b|\bAI\b|intelig[êe]ncia artificial|artificial intelligence|ChatGPT|OpenAI|\bClaude\b|Anthropic|Gemini|"
    r"Copilot|DeepSeek|\bLLMs?\b|chatbot|modelos? de linguagem|machine learning|aprendizado de m[áa]quina"
)
PROPAGANDA = re.compile(r"\bcupom\b|\boferta\b|% OFF|\bmais barato\b|\bpromo[çc][ãa]o\b|\bpatrocinad|\bpubli\b|R\$ ?\d+.*\b(Amazon|Magalu|Mercado Livre)\b", re.I)
# Jogos ficam fora do tema. Retrospectiva, rumor e assunto pesado pedem julgamento de gente; a rotina deixa de fora.
DEIXAR_DE_FORA = re.compile(r"retrospectiva|retrovisor|\brelembre|\bem 20\d\d:|\brumor|\bvazamento mostra|\brumou?rs?\b|\bdeals?\b|\bcoupon|year in review|suicide|sexual|\bnude|\bdeath\b|\bpode ganhar\b|\bpode lan[çc]ar\b|suic[íi]d|estupr|abuso sexual|\bnud[ez]|retardad|\bmorte\b|\bmorre|\bjogos\b|\bgames?\b|\bgamer|placas? de v[íi]deo|\bDLSS\b|\bFSR\b|upscaling|PlayStation|\bXbox\b|Nintendo", re.I)
# Completam a edição quando faltam notícias de IA. Vale só o título, para não trazer assunto solto.
INOVACAO = re.compile(
    r"\brob[ôo]s?\b|rob[óo]tic|humanoide|qu[âa]ntic|exoesqueleto|pr[óo]tese|implante cerebral|chip cerebral|Neuralink|impress[ãa]o 3D|impressora 3D|nanotecnolog|biotecnolog|"
    r"supercomputador|semicondutor|\bchips?\b|carros? aut[ôo]nomo|ve[íi]culos? aut[ôo]nomo|sem motorista|rob[ôo]t[áa]xi|realidade (aumentada|virtual|mista)|fus[ãa]o nuclear|"
    r"\binven[çct]|prot[óo]tipo|nova tecnologia|(cientistas|pesquisadores|engenheiros) (criam|desenvolvem|constroem)", re.I
)
FORA_DA_INOVACAO = re.compile(r"guerra|bombarde|m[íi]ssil|\barmas?\b|\bmilitar|celular|smartphone|\biPhone|Galaxy|notebook|processador|monitor|fone de ouvido|\bTVs?\b|a[çc][õo]es|bolsa|bitcoin|cripto", re.I)
# Lançamento de modelo: vale o título, que precisa dizer que algo saiu e de qual modelo se trata.
SAIU = r"\b(lan[çc]a\w*|lan[çc]ou|apresent\w+|anunci\w+|liber\w+|estrei\w+|cheg\w+|disponibiliz\w+|revel\w+|nov[oa]s?|abre|abriu|releas\w+|launch\w*|unveil\w*|introduc\w+|open-sourc\w+|debuts?|new)\b"
MODELO = (r"\bmodelos? (de (IA|linguagem|intelig[êe]ncia|racioc[íi]nio|v[íi]deo|imagem|voz)|abertos?|open)|\b(AI|language|reasoning|image|video|open(-source)?) models?\b|\bLLMs?\b|\bGPT-?\d|\bGemini \d|\bGemma\b|\bClaude (Opus|Sonnet|Haiku|Fable|\d)|"
          r"\b(Opus|Sonnet|Haiku) \d|\bGrok \d|\bLlama \d|\bMistral\b|\bDeepSeek\b|\bQwen|\bKimi\b|\bGLM\b|\bErnie\b|\bMiniMax\b|\bHunyuan\b|\bDoubao\b|\bExaone\b|\bSolar Pro\b|\bPhi-?\d")
# Relato que existe para vender o produto de quem escreve.
VENDE = re.compile(r"disclosure|\bwe (make|sell)\b|\bour (product|tool|platform|app|extension|pricing|customers)\b|sign up|free trial|Chrome Web Store|\$\d+ ?(/|per |a )mo", re.I)
TRABALHO = re.compile(
    r"\btrabalh|\bempresa|\bemprego|\bprofission|\bplanilha|\bExcel\b|\bWord\b|\bPowerPoint\b|\bDocs\b|\bGmail\b|\bWorkspace\b|"
    r"\bprivacidade|\bdados pessoais|\bLGPD\b|\bseguran[çc]a|\blei\b|\bprojeto de lei|\bgolpe|\bferramenta|\brecurso|\bwork|\bprivacy|\bsecurity|\bjobs?\b", re.I
)
# A ordem importa: vale a primeira que combinar com o título ou, se nenhuma, com o começo do texto.
ASSUNTOS = [
    ("Segurança", r"hacker|invas|invad|golpe|vulnerab|ataque|cibern"),
    ("Privacidade", r"privacidade|coletava|coleta de dados|dados pessoais|LGPD"),
    ("Trabalho", r"demiss|demit|funcion[áa]ri|\bemprego|\bsal[áa]rio|sindicato|carteira assinada"),
    ("Lei", r"projeto de lei|\blei\b|regulament|Congresso|Senado|C[âa]mara dos|tribunal|Justi[çc]a"),
    ("Pesquisa", r"estudo|pesquisador|cientista"),
    ("Modelos", rf"(?=.*{SAIU})(?=.*({MODELO}))"),
    ("Ferramentas", r"ChatGPT|Gemini|Claude|Copilot|recurso|ferramenta|aplicativo|\bapps?\b"),
]
VAZIAS = set("""a o as os um uma de do da dos das em no na nos nas por para com sem que se e ou ao aos mais menos como sobre apos ate the a an of
to in on for with and or is are was its it that this from by at as how why what new novo nova veja entenda diz says ia ai""".split())


class SoTexto(HTMLParser):
    BLOCOS = {"p", "br", "li", "h1", "h2", "h3", "h4", "div", "blockquote", "figcaption"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes, self.pular = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "figcaption", "iframe"):
            self.pular += 1
        elif tag in self.BLOCOS:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "figcaption", "iframe"):
            self.pular = max(0, self.pular - 1)
        elif tag in self.BLOCOS:
            self.partes.append("\n")

    def handle_data(self, data):
        if not self.pular:
            self.partes.append(data)


def limpar(bruto):
    leitor = SoTexto()
    leitor.feed(bruto or "")
    leitor.close()
    texto = "".join(leitor.partes)
    # Tira caracteres invisíveis, que podem esconder instruções.
    texto = "".join(c for c in texto if c == "\n" or unicodedata.category(c) not in ("Cc", "Cf", "Co", "Cn"))
    linhas = (" ".join(linha.split()) for linha in texto.split("\n"))
    texto = "\n".join(linha for linha in linhas if linha)
    # O Tecnoblog abre com um resumo pronto. Sem ele, o modelo resume a reportagem em vez de copiar.
    return re.sub(r"Resumo\s+IA\b.{0,1500}?Gerado com IA e revisado pela redação\s*", "", texto, flags=re.S)


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").lower()


def link_limpo(url, sites):
    """Só aceita https no site da própria fonte, sem os códigos de rastreio."""
    try:
        partes = urlsplit(url.strip())
        dono = (partes.hostname or "").lower()
        porta = partes.port
    except ValueError:
        return None
    if partes.scheme != "https" or partes.username or porta or not any(dono == s or dono.endswith("." + s) for s in sites):
        return None
    if re.search(r"[\s<>\"'{}\\]", partes.path):
        return None
    return urlunsplit(("https", dono, partes.path, "", ""))


def ler_data(texto):
    for leitor in (parsedate_to_datetime, lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))):
        try:
            data = leitor((texto or "").strip())
            return data if data.tzinfo else data.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            continue
    return None


def ler_feed(conteudo, fonte):
    if re.search(rb"<!ENTITY|<!DOCTYPE", conteudo[:20000], re.I):
        raise ValueError("feed com DOCTYPE ou ENTITY foi recusado")
    itens = []
    for no in ET.fromstring(conteudo).iter():
        if no.tag.split("}")[-1] not in ("item", "entry"):
            continue
        campos = {}
        for filho in no:
            nome = filho.tag.split("}")[-1]
            if nome == "link" and filho.get("href"):
                if filho.get("rel", "alternate") == "alternate":
                    campos.setdefault("link", filho.get("href"))
            else:
                campos.setdefault(nome, "".join(filho.itertext()))
        titulo = limpar(html.unescape(campos.get("title", ""))).replace("\n", " ")
        textos = [limpar(campos.get(c, "")) for c in ("encoded", "content", "description", "summary")]
        link = link_limpo(campos.get("link", ""), fonte["sites"])
        data = ler_data(campos.get("pubDate") or campos.get("published") or campos.get("updated") or campos.get("date"))
        if titulo and link and data:
            itens.append({"titulo": titulo, "texto": max(textos, key=len)[:MAXIMO_TEXTO], "link": link, "data": data, "fonte": fonte["nome"],
                          "completo": fonte["texto"] == "completo", "peso": fonte["peso"], "so_ia": fonte["so_ia"], "idioma": fonte.get("idioma", "pt"), "uso": fonte.get("uso", False), "so_modelos": fonte.get("so_modelos", False), "ignorar": fonte["ignorar_caminhos"]})
    return itens


def certificados():
    """O Python instalado pelo site python.org vem sem a lista de certificados do Mac."""
    contexto = ssl.create_default_context()
    if not contexto.get_ca_certs() and Path("/etc/ssl/cert.pem").exists():
        contexto.load_verify_locations("/etc/ssl/cert.pem")
    return contexto


def baixar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; leitor-rss/1.0)"})
    with urllib.request.urlopen(pedido, timeout=30, context=certificados()) as resposta:
        if urlsplit(resposta.geturl()).scheme != "https":
            raise ValueError("o feed saiu do https")
        conteudo = resposta.read(LIMITE_FEED + 1)
    if len(conteudo) > LIMITE_FEED:
        raise ValueError("feed grande demais")
    return conteudo


def coletar(agora, horas, avisos):
    fontes = json.loads((PASTA / "fontes.json").read_text(encoding="utf-8"))["fontes"]

    def tentar(fonte):  # um feed fora do ar não derruba os outros
        try:
            return ler_feed(baixar(fonte["url"]), fonte)
        except Exception as erro:
            return erro

    with ThreadPoolExecutor(6) as grupo:
        respostas = list(grupo.map(tentar, fontes))
    itens = []
    for fonte, lidos in zip(fontes, respostas):
        if isinstance(lidos, Exception):
            avisos.append(f"{fonte['nome']}: não foi lido ({type(lidos).__name__})")
            continue
        recentes = [i for i in lidos if timedelta(0) <= agora - i["data"] <= timedelta(hours=prazo(i, horas))]
        avisos.append(f"{fonte['nome']}: {len(recentes)} de {len(lidos)} itens no prazo")
        itens += recentes
    return itens


def prazo(item, horas):
    """Lançamento de modelo e inovação são poucos e não envelhecem em um dia: valem os dos últimos três."""
    if item.get("uso"):  # um jeito de usar IA não envelhece em uma semana
        return max(horas, 168)
    return max(horas, 72) if e_inovacao(item) or e_modelo(item) else horas


def e_modelo(item):
    return bool(re.search(SAIU, item["titulo"], re.I) and re.search(MODELO, item["titulo"], re.I))


def e_inovacao(item):
    """Novidade de tecnologia ou ciência que não fala de IA."""
    return not item["so_ia"] and not fala_de_ia(item) and bool(INOVACAO.search(item["titulo"])) and not FORA_DA_INOVACAO.search(item["titulo"])


def fala_de_ia(item):
    # Uma menção perdida no meio do texto não faz da notícia uma notícia de IA.
    return bool(FALA_DE_IA.search(item["titulo"])) or len(FALA_DE_IA.findall(item["texto"][:1500])) >= 3


def serve(item):
    if any(p in urlsplit(item["link"]).path for p in item["ignorar"]):
        return False
    if PROPAGANDA.search(item["titulo"]) or DEIXAR_DE_FORA.search(item["titulo"]):
        return False
    if item["so_modelos"] and not e_modelo(item):  # o resto do que este site publica é assunto local
        return False
    if item["uso"] and VENDE.search(item["texto"]):
        return False
    return item["so_ia"] or fala_de_ia(item) or e_inovacao(item)


def assunto(item):
    if item.get("inovacao"):
        return "Inovação"
    if item.get("uso"):
        return "Jeitos de usar"
    for trecho in (item["titulo"], item["texto"][:500]):
        for nome, padrao in ASSUNTOS:
            if nome == "Modelos" and trecho != item["titulo"]:  # no texto, citar um modelo lançado é comum
                continue
            if re.search(padrao, trecho, re.I):
                return nome
    return "Mercado"


def palavras(texto):
    return {p for p in re.findall(r"[a-z0-9]{3,}", sem_acento(texto)) if p not in VAZIAS}


def nomes(item):
    achados = re.findall(r"\b[A-Z][\wÀ-ÿ]*[A-Za-zÀ-ÿ0-9]{2,}", item["titulo"] + ". " + item["texto"][:500])
    return {sem_acento(n) for n in achados} - VAZIAS


def mesmo_titulo(a, b):
    a, b = palavras(a), palavras(b)
    return bool(a and b) and len(a & b) / len(a | b) >= 0.4


def mesma_noticia(a, b, frequencia, raro=6):
    if a["link"] == b["link"]:
        return True
    if mesmo_titulo(a["titulo"], b["titulo"]):
        return True
    # Entre idiomas sobram os nomes próprios. "Google" sozinho não basta: conta mais o nome raro no dia.
    comuns = nomes(a) & nomes(b)
    raros = {n for n in comuns if frequencia[n] <= raro}
    no_titulo = palavras(a["titulo"]) & palavras(b["titulo"])
    return (len(raros) >= 3 and len(no_titulo) >= 1) or (len(raros) >= 1 and len(no_titulo) >= 2)


def agrupar(itens):
    frequencia = {}
    for item in itens:
        for nome in nomes(item):
            frequencia[nome] = frequencia.get(nome, 0) + 1
    raro = max(6, len(itens) // 6)
    grupos = []
    for item in sorted(itens, key=lambda i: (-i["completo"], -i["peso"], -len(i["texto"]))):
        for grupo in grupos:
            if mesma_noticia(item, grupo[0], frequencia, raro):  # compara só com a principal, para o grupo não crescer em cadeia
                grupo.append(item)
                break
        else:
            grupos.append([item])
    return grupos


def candidatas(itens, ja_usados, agora):
    bons = [i for i in itens if serve(i)]
    # Dois relatos que citam o Claude Code não são a mesma notícia.
    usos = {i["link"]: i for i in bons if i.get("uso")}
    grupos = agrupar([i for i in bons if not i.get("uso")]) + [[i] for i in usos.values()]
    prontas = []
    for grupo in grupos:
        principal = grupo[0]
        if any(i["link"] in ja_usados for i in grupo):
            continue
        if not principal["completo"] or len(principal["texto"]) < MINIMO_TEXTO:
            continue
        outras = {i["fonte"] for i in grupo} - {principal["fonte"]}
        horas = (agora - principal["data"]).total_seconds() / 3600
        trabalho = len(set(m.lower() for m in TRABALHO.findall(principal["titulo"] + " " + principal["texto"][:1200])))
        nota = principal["peso"] + 3 * len(outras) + min(trabalho, 4) + 3 * e_modelo(principal) - horas / 24
        prontas.append({**principal, "confirmada_por": sorted(outras), "inovacao": e_inovacao(principal), "nota": round(nota, 2)})
    return sorted(prontas, key=lambda i: -i["nota"])
