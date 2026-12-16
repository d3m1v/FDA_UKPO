#!/usr/bin/env bash
# Запуск Docker Bench for Security (контейнеры и образы) и краткая сводка.
set -euo pipefail
OUT="${1:-reports/docker-bench}"
mkdir -p "$OUT"
BENCH_DIR="$(mktemp -d)"
SUDO=()
if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
  SUDO=(sudo)
fi
git clone --depth 1 https://github.com/docker/docker-bench-security.git "$BENCH_DIR"
cd "$BENCH_DIR"
"${SUDO[@]}" ./docker-bench-security.sh -c container_images,container_runtime -l "$BENCH_DIR/docker-bench.log" || true
cd - >/dev/null
cp "$BENCH_DIR"/docker-bench.log* "$OUT"/ 2>/dev/null || true
{
  echo "PASS=$(grep -c '\[PASS\]' "$OUT/docker-bench.log" || true)"
  echo "WARN=$(grep -c '\[WARN\]' "$OUT/docker-bench.log" || true)"
  echo "INFO=$(grep -c '\[INFO\]' "$OUT/docker-bench.log" || true)"
} | tee "$OUT/summary.txt"
