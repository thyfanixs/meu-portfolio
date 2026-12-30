#!/bin/bash
# Monta a edição no Mac. Espera o llama.cpp e o modelo em ~/newsletter-ia/.
# A chave do Brevo, se houver, fica no app Senhas/Acesso às Chaves do Mac e nunca em arquivo.
set -euo pipefail
PASTA="$(cd "$(dirname "$0")/.." && pwd)"
IA="${NEWSLETTER_IA:-$HOME/newsletter-ia}"
python3 "$PASTA/rotina.py" --servidor "$IA/llama/llama-server" --modelo "$IA/modelo.gguf"
if grep -q '"modo": "rascunho"' "$PASTA/envio.json"; then
  BREVO_API_KEY="$(security find-generic-password -s brevo-newsletter -w)" \
    python3 "$PASTA/brevo.py" "$PASTA/saida/$(TZ=America/Sao_Paulo date +%F).json" --criar
fi
