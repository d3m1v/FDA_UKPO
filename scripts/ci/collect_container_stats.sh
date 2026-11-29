#!/usr/bin/env bash
# Снимок потребления ресурсов контейнерами -> CSV (простейший мониторинг).
set -euo pipefail
OUT="${1:-reports/container_stats.csv}"
mkdir -p "$(dirname "$OUT")"
echo "timestamp,name,cpu_percent,mem_usage,mem_percent,net_io,block_io" > "$OUT"
docker stats --no-stream --format '{{.Name}},{{.CPUPerc}},"{{.MemUsage}}",{{.MemPerc}},"{{.NetIO}}","{{.BlockIO}}"' \
  | while IFS= read -r line; do echo "$(date -u +%FT%TZ),$line" >> "$OUT"; done
cat "$OUT"
