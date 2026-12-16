# Changelog

Формат: [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/), версионирование: [SemVer](https://semver.org/lang/ru/).

## [Unreleased]

## [1.1.0] - 2026-12-16
### Added
- Скрипт `scripts/tools/prints_to_logging.py` для AST-замены `print` на логгер.
- Тесты модуля логирования `tests/test_logging.py`.
- Проверка Conventional Commits: job `commit-lint`, хук `.githooks/commit-msg`, шаблоны `.gitmessage` и Pull Request.
- Веб-интерфейс на Streamlit (`python/FDA_streamlit_app.py`) и его контейнеризация: `Dockerfile.streamlit`, `requirements-streamlit.txt`, сервис `streamlit` под профилем `ui` в `docker-compose.yml`; просмотр таблиц и графиков результатов.
- Проверка образа Streamlit в CI: Hadolint, Trivy и smoke-тест.
- Скрипт деплоя `scripts/deploy.sh`: загрузка образов `mongo` и `streamlit` из GHCR, запуск с проверкой готовности и автоматический откат на предыдущую версию при ошибке.
- Job `deploy` в CI/CD: запуск на self-hosted runner (`fda-deploy`) в окружении `production` по тегу `v*.*.*` при переменной `FDA_DEPLOY_ENABLED=true`.
- Публикация образа `streamlit` в GHCR при релизе (вместе с `analysis` и `collector-weather`).
- Пайплайн GitLab CI (`.gitlab-ci.yml`), повторяющий проверки GitHub Actions: `lint → build → bench → security → release → deploy`, с публикацией образов в GitLab Container Registry, созданием GitLab Release и ручным деплоем на runner с тегом `fda-deploy`.
- Автоматическая сборка Windows-дистрибутива в CI (job `windows-dist`: MSVC, MS-MPI, PyInstaller) с публикацией артефакта `windows-dist` и `FDA-Analyzer-X.Y.Z-windows-x64.zip` в релизе; результаты автора берутся из `release_data/`.
- Возвращена точка входа `python/FDA_web_app.py` (GUI и CLI-команды `analyze`, `plots`, `bench`, `examples`, `info`, `worker`).

### Changed
- Сборщики данных (`FDA_flights_data_collection.py`, `FDA_weather_data_collection.py`) переведены с `print` на модуль `FDA_logging`.
- Анализатор `python/FDA_main_analyzer.py` переведён с `print` на модуль `FDA_logging`.
- `FDA_logging` пишет в текущий `sys.stdout`, поэтому перехват вывода (в том числе в GUI) продолжает работать.
- Сканирование безопасности: `trivy-action` v0.35.0 и Trivy v0.69.3 — проверенные безопасные версии (GHSA-69fq-xp46-6x23).
- `CONTRIBUTING.md` описывает фактический процесс: ветки, Pull Request, защита `main`.
- В `.gitignore` добавлена папка `data/` с локальными результатами анализа.

### Fixed
- `scripts/ci/docker_bench.sh`: Docker Bench for Security запускается без `sudo` (от текущего/root-пользователя в контейнере CI).
- Исправлены ошибки CI сборки дистрибутива: экранирование PowerShell-переменной `${f}`, принудительный UTF-8-вывод в `FDA_build_dist.py`, очистка сторонних apt-репозиториев перед `apt-get update` в `Dockerfile.analysis`.

## [1.0.0] - 2026-11-29
### Added
- Сбор погоды (Open-Meteo, METAR) и рейсов (AeroDataBox) в MongoDB.
- C++14 ядро (OpenMP, SIMD, MPI): скользящая корреляция Пирсона, вызов из Python через ctypes.
- Анализатор, графики, бенчмарк, десктопное приложение FDA Analyzer (Tkinter), сборка `.exe` под Windows.
- Контейнеризация: `Dockerfile.analysis`, `Dockerfile.collector`, `docker-compose.yml` (MongoDB, сборщики, анализатор), `.env.example`.
- CI/CD на GitHub Actions: lint (ruff, cppcheck, ShellCheck, Hadolint), сборка и тесты C++ (CTest + MPI), pytest, бенчмарк, сканирование безопасности (Trivy, Docker Bench), релиз по тегу.
- Метрики сборки и бенчмарка в `metrics.csv`, снимок ресурсов контейнеров, отчёты Trivy и Docker Bench как артефакты CI.
- Модуль логирования `python/FDA_logging.py` (уровень и JSON-формат через переменные окружения).
- Документация: `README.md`, `DEVOPS.md`, `CONTRIBUTING.md`.

### Changed
- CMake: опция `FDA_NATIVE` (по умолчанию `ON`). С `-DFDA_NATIVE=OFF` библиотека собирается без `-march=native` и работает на любом x86-64 процессоре; так собираются CI и Docker-образы.

### Fixed
- `aviation_analysis.h`: экспорт символов через макрос `FDA_API`, библиотека собирается не только в MSVC, но и в GCC/Clang на Linux.
- Юнит-тесты: кроссплатформенное выровненное выделение памяти вместо `_aligned_malloc`; `assert()` теперь работает и в Release-сборке (раньше при `-DNDEBUG` проверки не выполнялись).
