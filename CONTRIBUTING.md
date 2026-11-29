# Правила работы с репозиторием

- Ветка `main` защищена: изменения только через Pull Request с зелёным CI.
- Под каждую задачу — Issue и отдельная ветка: `feature/<кратко>`, `fix/<кратко>`, `docs/<кратко>`.
- Коммиты в формате Conventional Commits: `feat:`, `fix:`, `docs:`, `ci:`, `build:`, `test:`, `refactor:`;
  закрытие задачи — `Closes #N`.
- Версии по SemVer, теги аннотированные: `vMAJOR.MINOR.PATCH`. Релиз: `scripts/release.sh X.Y.Z`
  (раздел `[X.Y.Z]` в CHANGELOG.md должен существовать).
- Секреты (`RAPIDAPI_KEY`, пароль MongoDB) только в `.env` / GitHub Secrets, в Git не попадают.
