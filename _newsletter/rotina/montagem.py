"""Preenche o modelo.html com uma edição guardada em JSON.

Uso: python3 _newsletter/rotina/montagem.py _newsletter/edicoes/2026-12-30.json
"""
import base64
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

MODELO = Path(__file__).resolve().parent.parent / "modelo.html"
COMECO, FIM = "<!-- texto: começo -->", "<!-- texto: fim -->"

SERIFA = "font-family:Georgia,'Times New Roman',serif"
TITULO = "font-family:Syne,'Arial Black',Arial,sans-serif;font-weight:800"
LINHA = "1px solid #2f6f5b"
SITE = "https://thyfani.com.br/assets/"
# Ilustrações próprias (veja _newsletter/ilustracoes). Assunto sem desenho usa a geral.
GERAL = ("newsletter-geral.png", "Ilustração de um jornal aberto, com quadradinhos subindo da página")
# Cada assunto tem duas, que se revezam. A primeira vale quando a edição não diz qual usar.
ILUSTRACOES = {assunto: [(f"newsletter-{nome}.png", "Ilustração de " + texto) for nome, texto in lista] for assunto, lista in {
    "Segurança": [("seguranca", "um cadeado fechado preso a uma corrente"), ("seguranca2", "um escudo com um sinal de atenção, cercado por setas")],
    "Privacidade": [("privacidade", "um computador com uma fechadura na tela e uma lupa sobre uma impressão digital"), ("privacidade2", "um olho coberto por uma tarja")],
    "Trabalho": [("trabalho", "uma mala de trabalho entre papéis empilhados e uma caneca"), ("trabalho2", "um crachá ao lado de uma engrenagem")],
    "Lei": [("lei", "uma balança com um livro de um lado e um chip do outro"), ("lei2", "um martelo de juiz batendo na base")],
    "Pesquisa": [("pesquisa", "um microscópio que amplia quadradinhos"), ("pesquisa2", "frascos de laboratório com bolhas quadradas")],
    "Ferramentas": [("ferramentas", "uma chave de boca e uma chave de fenda cruzadas sobre uma engrenagem"), ("ferramentas2", "um celular cheio de quadradinhos, com um cursor")],
    "Mercado": [("mercado", "um gráfico de barras que sobem e descem"), ("mercado2", "pilhas de moedas")],
    "Modelos": [("inovacao2", "uma lâmpada com um circuito dentro"), ("pesquisa", "um microscópio que amplia quadradinhos")],
    "Jeitos de usar": [("ferramentas2", "um celular cheio de quadradinhos, com um cursor"), ("trabalho", "uma mala de trabalho entre papéis empilhados e uma caneca")],
    "Inovação": [("inovacao", "um braço de robô empilhando quadradinhos"), ("inovacao2", "uma lâmpada com um circuito dentro")],
}.items()}
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
DIAS = "Segunda-feira Terça-feira Quarta-feira Quinta-feira Sexta-feira Sábado Domingo".split()


def seguro(texto):
    # As chaves duplas são códigos do Brevo: um texto de fora não pode criar códigos novos.
    texto = html.escape(texto, quote=True)
    return texto.replace("{", "&#123;").replace("}", "&#125;")


def claro(conteudo):
    """Letra branca ou cinza. As duas marcas a protegem do modo escuro do Gmail no celular (veja o estilo no modelo.html)."""
    return f'<span class="tela"><span class="tinta">{conteudo}</span></span>'


def link(url):
    partes = urlsplit(url)
    if partes.scheme != "https" or not partes.netloc or re.search(r"[\s<>\"'{}]", url):
        raise ValueError(f"link recusado: {url!r}")
    return html.escape(url, quote=True)


def data_por_extenso(iso):
    dia = date.fromisoformat(iso)
    return f"{DIAS[dia.weekday()]}, {dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def fontes(item):
    return ", ".join(
        f'<a href="{link(f["link"])}" style="color:#00f5a0;text-decoration:underline">{seguro(f["nome"])}</a>'
        + (claro(f' ({seguro(f["data"])})') if f.get("data") else "")
        for f in item["fontes"]
    )


def proxima_ilustracao(assunto, historico):
    """O desenho que o assunto não usou da última vez. `historico` guarda, por dia, o que cada edição usou."""
    arquivos = [arquivo for arquivo, _ in ILUSTRACOES.get(assunto, [GERAL])]
    for dia in sorted(historico, reverse=True):
        for posicao, arquivo in enumerate(arquivos):
            if arquivo in historico[dia]:
                return arquivos[(posicao + 1) % len(arquivos)]
    return arquivos[0]


def ilustracao(item, escolhida=None):
    opcoes = ILUSTRACOES.get(item.get("assunto"), [GERAL])
    arquivo, descricao = next((o for o in opcoes if o[0] == escolhida), opcoes[0])
    # O texto alternativo tem cor e tamanho próprios, para ficar bom quando o e-mail bloqueia imagens.
    return (f'<img src="{SITE}{arquivo}" width="680" alt="{seguro(descricao)}" style="display:block;width:100%;max-width:680px;height:auto;margin:0 0 18px;border:{LINHA};box-sizing:border-box;'
            f'{SERIFA};font-style:italic;font-size:14px;line-height:20px;color:#a9a9c2">')


def imagens():
    return {SITE + arquivo for opcoes in ([GERAL], *ILUSTRACOES.values()) for arquivo, _ in opcoes}


def noticia(item, manchete=False, desenho=None):
    """Uma notícia. A manchete é maior e começa com letra capitular, como em jornal."""
    letra, entrelinha = (18, 28) if manchete else (16, 25)
    corpo = f"{SERIFA};font-size:{letra}px;line-height:{entrelinha}px;color:#e8e8f0"
    titulo = "font-size:38px;line-height:42px;color:#00f5a0" if manchete else "font-size:20px;line-height:25px;color:#e8e8f0"
    primeiro, *outros = [claro(seguro(p)) for p in item["aconteceu"].split("\n")]
    if manchete:
        capitular = f"float:left;{TITULO};font-size:58px;line-height:50px;padding:5px 10px 0 0;color:#00f5a0"
        texto = item["aconteceu"].split("\n")[0]
        primeiro = f'<span style="{capitular}">{seguro(texto[0])}</span>{claro(seguro(texto[1:]))}'
    linhas = []
    if item.get("assunto"):
        linhas.append(
            f'<p style="margin:0 0 8px;{SERIFA};font-style:italic;font-size:15px;line-height:20px;color:#c9c9da">'
            f'<span style="color:#00f5a0;font-style:normal">&#9632;</span> {claro(seguro(item["assunto"]))}</p>')
    linhas += [
        f'<h2{" class=" + chr(34) + "manchete" + chr(34) if manchete else ""} style="margin:0 0 14px;{TITULO};{titulo};word-wrap:break-word;overflow-wrap:break-word">{seguro(item["titulo"]) if manchete else claro(seguro(item["titulo"]))}</h2>',
        *([ilustracao(item, desenho)] if manchete else []),
        *(f'<p style="margin:0 0 14px;{corpo}">{p}</p>' for p in (primeiro, *outros)),
        f'<p style="margin:0;{SERIFA};font-size:14px;line-height:21px;color:#a9a9c2">{claro("Fonte: ")}{fontes(item)} '
        '<span style="color:#00f5a0">&#9632;</span></p>',
    ]
    return "\n".join(linhas)


def quadro(item):
    """Dica, explicação ou curiosidade. O texto vem pronto de quadros.json, já conferido; a IA da rotina não escreve nenhum."""
    return (f'<p style="margin:0 0 8px;{SERIFA};font-style:italic;font-size:15px;line-height:20px;color:#00f5a0">&#9632; {seguro(item["tipo"])}</p>'
            f'<h2 style="margin:0 0 10px;{TITULO};font-size:19px;line-height:24px;color:#00f5a0;word-wrap:break-word;overflow-wrap:break-word">{seguro(item["titulo"])}</h2>'
            f'<p style="margin:0 0 12px;{SERIFA};font-size:16px;line-height:25px;color:#e8e8f0">{claro(seguro(item["texto"]))}</p>'
            f'<p style="margin:0;{SERIFA};font-size:14px;line-height:21px;color:#a9a9c2">{claro("Para saber mais: ")}{fontes({"fontes": [item["fonte"]]})}</p>')


def faixa_de_quadros(par):
    fundo = "background-color:#0f1a1a;background-image:linear-gradient(#0f1a1a,#0f1a1a)"
    celulas = "".join(
        f'<td class="coluna{" segunda" if n else ""}" width="50%" valign="top" style="width:50%;{"border-left:" + LINHA + ";" if n else ""}padding:0"><div style="padding:18px 18px 20px">{quadro(q)}</div></td>'
        for n, q in enumerate(par))
    return (f'<tr><td style="padding:26px 0 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#0f1a1a" '
            f'style="{fundo};border:1px solid #00f5a0"><tr>{celulas}</tr></table></td></tr>')


def montar(edicao):
    pagina = MODELO.read_text(encoding="utf-8")
    manchete, *outras = edicao["noticias"]
    linhas = [f'<tr><td style="padding:26px 0 0">{noticia(manchete, True, edicao.get("ilustracao"))}</td></tr>']
    if edicao.get("quadros"):  # logo depois da manchete, porque é a parte para quem está começando
        linhas.append(faixa_de_quadros(edicao["quadros"]))
    for n in range(0, len(outras), 2):
        par = outras[n:n + 2]
        borda = "4px double #00f5a0" if n == 0 else LINHA
        if len(par) == 2:
            celulas = (
                f'<td class="coluna" width="50%" valign="top" style="width:50%;padding:22px 18px 24px 0;border-right:{LINHA}">{noticia(par[0])}</td>'
                f'<td class="coluna segunda" width="50%" valign="top" style="width:50%;padding:22px 0 24px 18px">{noticia(par[1])}</td>')
        else:
            celulas = f'<td valign="top" style="padding:22px 0 24px">{noticia(par[0])}</td>'
        margem = "26px" if n == 0 else "0"
        linhas.append(
            f'<tr><td style="padding:{margem} 0 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="border-top:{borda}"><tr>{celulas}</tr></table></td></tr>')
    antes, resto = pagina.split(COMECO)
    depois = resto.split(FIM)[1]
    pagina = antes + "\n".join(linhas) + depois
    trocas = {
        "<title>Assunto da edição</title>": f'<title>{seguro(edicao["titulo_email"])}</title>',
        "Uma frase que aparece ao lado do assunto na caixa de entrada.": seguro(edicao["previa"]),
        "Dia da edição": data_por_extenso(edicao["dia"]),
        "Número da edição": f'Edição nº {int(edicao["numero"])}' if edicao.get("numero") else "Edição diária",
    }
    for velho, novo in trocas.items():
        if pagina.count(velho) != 1:
            raise ValueError(f"o modelo mudou; não achei: {velho}")
        pagina = pagina.replace(velho, novo)
    for codigo in ("{{ unsubscribe }}", "{{ mirror }}"):
        if pagina.count(codigo) != 1:
            raise ValueError(f"falta o código {codigo}")
    return pagina


def previa(pagina):
    """Cópia para olhar no computador, com as imagens dentro do arquivo. Não serve para enviar."""
    def embutir(achado):
        arquivo = MODELO.parent.parent / "assets" / achado.group(1)
        return "data:image/png;base64," + base64.b64encode(arquivo.read_bytes()).decode()
    return re.sub(r"https://thyfani\.com\.br/assets/([\w-]+\.png)", embutir, pagina)


if __name__ == "__main__":
    origem = Path(sys.argv[1])
    pagina = montar(json.loads(origem.read_text(encoding="utf-8")))
    destino = origem.with_suffix(".html")
    destino.write_text(pagina, encoding="utf-8")
    copia = origem.with_name(origem.stem + "-previa.html")
    copia.write_text(previa(pagina), encoding="utf-8")
    print(destino, copia, sep="\n")
