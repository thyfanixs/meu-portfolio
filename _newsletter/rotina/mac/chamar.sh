#!/bin/bash
# Chama a newsletter do dia pelo Mac, porque o relógio do GitHub não dispara. Só chama se ela ainda não rodou hoje.
# Usa o login do gh que já está neste computador; nenhuma chave fica aqui.
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
R=thyfanixs/meu-portfolio
export TZ=America/Sao_Paulo
echo "$(date '+%d/%m %H:%M')"
[ "$(date +%H%M)" -ge 0717 ] || { echo "Ainda não são 7h17."; exit 0; }
rodadas() { gh api -X GET "repos/$R/actions/workflows/newsletter.yml/runs" -f created=">=$(date +%Y-%m-%d)T00:00:00-03:00" --jq .total_count; }
total="$(rodadas)"
[ "$total" = 0 ] || { echo "Já rodou hoje. Nada a fazer."; exit 0; }
gh workflow run newsletter.yml -R "$R" --ref main
for _ in $(seq 12); do sleep 5; [ "$(rodadas)" = 0 ] || { echo "Chamada."; exit 0; }; done
echo "A rodada não apareceu."; exit 1
