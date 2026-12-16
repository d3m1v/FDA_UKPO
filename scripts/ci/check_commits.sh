#!/usr/bin/env bash
# Проверяет, что сообщения коммитов (и заголовок Pull Request) соответствуют Conventional Commits.
# Использование: bash scripts/ci/check_commits.sh <диапазон git> [заголовок PR]
#   bash scripts/ci/check_commits.sh origin/main..HEAD "feat(ui): add dashboard"
set -euo pipefail

RANGE="${1:?Укажите диапазон коммитов, например origin/main..HEAD}"
TITLE="${2:-}"
PATTERN='^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9_./-]+\))?!?: .{3,}'
bad=0

check() {
  local what="$1" subject="$2"
  case "$subject" in
    Merge\ *) return 0 ;;
  esac
  if ! [[ "$subject" =~ $PATTERN ]]; then
    echo "::error::$what не соответствует Conventional Commits: $subject"
    bad=1
  fi
}

if [ -n "$TITLE" ]; then
  check "Заголовок Pull Request" "$TITLE"
fi

while IFS= read -r line; do
  [ -n "$line" ] || continue
  check "Коммит ${line%% *}" "${line#* }"
done < <(git log --format='%h %s' "$RANGE")

if [ "$bad" -ne 0 ]; then
  echo "Формат: <тип>(<область>): <описание>, тип: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert"
  exit 1
fi
echo "Все сообщения соответствуют Conventional Commits"
