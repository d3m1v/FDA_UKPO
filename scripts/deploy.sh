#!/usr/bin/env bash
# Деплой версии на машину, где запущен runner: загрузка образов из реестра,
# замена работающих контейнеров, проверка состояния и автоматический откат.
#
# Использование:   bash scripts/deploy.sh 1.1.0
# Переменные:      FDA_IMAGE_PREFIX  префикс образов (по умолчанию ghcr.io/d3m1v/flight-delay)
#                  FDA_DEPLOY_DIR    каталог состояния (по умолчанию ~/.fda-deploy)
# Перед запуском нужно выполнить docker login в реестр (это делает job пайплайна).
set -euo pipefail

VERSION="${1:?Укажите версию, например 1.1.0}"
VERSION="${VERSION#v}"
DEPLOY_DIR="${FDA_DEPLOY_DIR:-$HOME/.fda-deploy}"
export FDA_IMAGE_PREFIX="${FDA_IMAGE_PREFIX:-ghcr.io/d3m1v/flight-delay}"
export FDA_RESULTS_DIR="$DEPLOY_DIR/results"
export FDA_PLOTS_DIR="$DEPLOY_DIR/plots"
STATE_FILE="$DEPLOY_DIR/current_version"
ENV_FILE="$DEPLOY_DIR/.env"

mkdir -p "$FDA_RESULTS_DIR" "$FDA_PLOTS_DIR"
if [ ! -f "$ENV_FILE" ]; then
  cp .env.example "$ENV_FILE"
  echo "Создан $ENV_FILE из шаблона: задайте свой пароль MongoDB и при необходимости FDA_BIND=0.0.0.0"
fi
PREVIOUS=""
if [ -f "$STATE_FILE" ]; then
  PREVIOUS="$(cat "$STATE_FILE")"
fi

# compose <версия> <аргументы docker compose...>
compose() {
  local tag="$1"
  shift
  FDA_TAG="$tag" docker compose --env-file "$ENV_FILE" --profile ui "$@"
}

echo "== Деплой версии $VERSION (предыдущая: ${PREVIOUS:-нет}) =="
compose "$VERSION" pull mongo streamlit

if compose "$VERSION" up -d --wait --no-build mongo streamlit; then
  echo "$VERSION" > "$STATE_FILE"
  echo "== Версия $VERSION запущена =="
  compose "$VERSION" ps
else
  echo "== Ошибка запуска версии $VERSION =="
  compose "$VERSION" logs --tail 50 streamlit || true
  if [ -n "$PREVIOUS" ]; then
    echo "== Откат на версию $PREVIOUS =="
    compose "$PREVIOUS" up -d --wait --no-build mongo streamlit
  fi
  exit 1
fi
