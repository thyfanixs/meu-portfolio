"""Transforma os desenhos de desenho.html em PNG leve, na pasta assets/.

python3 _newsletter/ilustracoes/gerar.py privacidade geral      (usa o Google Chrome, sem abrir janela)
"""
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CORES = [tuple(round(a + (b - a) * n / 15) for a, b in zip((10, 10, 15), (0, 245, 160))) for n in range(16)]


def pixels(png):
    """Lê o PNG do Chrome (8 bits por cor, sem entrelaçar)."""
    pos, dados = 8, b""
    while pos < len(png):
        tamanho, tipo = struct.unpack(">I4s", png[pos:pos + 8])
        corpo = png[pos + 8:pos + 8 + tamanho]
        if tipo == b"IHDR":
            largura, altura, _, cor = struct.unpack(">IIBB", corpo[:10])
        elif tipo == b"IDAT":
            dados += corpo
        pos += tamanho + 12
    n = {2: 3, 6: 4}[cor]
    dados, anterior, linhas = zlib.decompress(dados), bytearray(largura * n), []
    for y in range(altura):
        inicio = y * (largura * n + 1)
        filtro, linha = dados[inicio], bytearray(dados[inicio + 1:inicio + 1 + largura * n])
        for i in range(len(linha)):
            a, b, d = linha[i - n] if i >= n else 0, anterior[i], anterior[i - n] if i >= n else 0
            p = a + b - d
            soma = (0, a, b, (a + b) // 2, min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - d), 2, d))[2])[filtro]
            linha[i] = (linha[i] + soma) & 255
        linhas.append(linha)
        anterior = linha
    return largura, altura, n, linhas


def leve(png):
    """Só 16 tons, do fundo ao verde: o arquivo fica pequeno e continua nítido."""
    largura, altura, n, linhas = pixels(png)
    saida = bytearray()
    for linha in linhas:
        tons = [min(15, max(0, round((linha[x * n + 1] - 10) / 235 * 15))) for x in range(largura)]
        saida += b"\0" + bytes(tons[x] << 4 | tons[x + 1] for x in range(0, largura, 2))
    parte = lambda tipo, corpo: struct.pack(">I", len(corpo)) + tipo + corpo + struct.pack(">I", zlib.crc32(tipo + corpo))
    return (b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 4, 3, 0, 0, 0))
            + parte(b"PLTE", b"".join(bytes(c) for c in CORES)) + parte(b"IDAT", zlib.compress(bytes(saida), 9)) + parte(b"IEND", b""))


for nome in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as pasta:
        foto = Path(pasta) / "foto.png"
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--user-data-dir={pasta}/perfil", "--window-size=1200,500", f"--screenshot={foto}",
                        (PASTA / "desenho.html").as_uri() + "#" + nome], check=True, capture_output=True)
        destino = PASTA.parent.parent / "assets" / f"newsletter-{nome}.png"
        destino.write_bytes(leve(foto.read_bytes()))
        print(destino.name, destino.stat().st_size // 1024, "KB")
