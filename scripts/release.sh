#!/usr/bin/env bash
# Использование: scripts/release.sh 1.0.0
# Проверяет чистоту дерева и CHANGELOG, создаёт аннотированный тег vX.Y.Z и пушит его.
set -euo pipefail
VERSION="${1:?Укажите версию, например 1.0.0}"
if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Версия должна быть в формате X.Y.Z"
  exit 1
fi
if ! git diff --quiet || ! git diff --cached --quiet; then
  echo "Есть незакоммиченные изменения"
  exit 1
fi
if ! grep -q "^## \[$VERSION\]" CHANGELOG.md; then
  echo "В CHANGELOG.md нет раздела [$VERSION]"
  exit 1
fi
git tag -a "v$VERSION" -m "Release v$VERSION"
git push origin "v$VERSION"
echo "Тег v$VERSION отправлен, GitHub Actions выпустит релиз."
