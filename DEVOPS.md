# DevOps-сопровождение проекта Flight Delays Analysis

Этот документ описывает контейнеризацию, пайплайн CI/CD и выпуск релизов. Описание самого проекта: [README.md](README.md).

## Состав контейнеров

| Сервис | Образ | Назначение |
|---|---|---|
| `mongo` | `mongo:7.0` | Хранение данных: БД `aviation_weather` (коллекции `hourly_weather`, `metar_weather`) и БД `aviation_flights` (коллекция `flights`) |
| `collector-weather`, `collector-flights` | `Dockerfile.collector` | Сбор Open-Meteo/METAR и AeroDataBox |
| `analysis` | `Dockerfile.analysis` | C++14 + OpenMP + MPI (`libaviation_analysis.so`) и `FDA_main_analyzer.py` |
| `streamlit` | `Dockerfile.streamlit` | Веб-интерфейс на Streamlit (профиль `ui`, порт `8501`) |

Графический интерфейс (Tkinter, `FDA_desktop_app.py`) запускается на машине пользователя и поставляется как `FDA-Analyzer.exe` для Windows; в контейнер он не помещается.

Контейнеры сборщиков и анализатора запускаются от непривилегированного пользователя, с `read_only`, `cap_drop: ALL` и `no-new-privileges`. У всех образов есть `HEALTHCHECK`, у MongoDB — healthcheck в compose. Порт MongoDB открыт только на `127.0.0.1`.

## Быстрый старт

```bash
cp .env.example .env              # PowerShell: Copy-Item .env.example .env
# заполнить пароль MongoDB (только буквы и цифры) и RAPIDAPI_KEY
docker compose up -d --wait mongo
docker compose --profile collect run --rm collector-weather
docker compose --profile collect run --rm collector-flights
docker compose --profile analyze run --rm analysis --airport ULLI --windows 24,168
docker compose --profile ui up -d --wait streamlit
```

Результаты: `./results`, графики: `./plots`. Переменные окружения описаны в `.env.example`; `MONGO_URI` для контейнеров собирается в `docker-compose.yml` из логина и пароля.

## Пайплайн CI/CD (`.github/workflows/ci.yml`)

`commit-lint → lint → build → test → bench → security → windows-dist → release → deploy`

| Job | Что делает |
|---|---|
| `commit-lint` | `scripts/ci/check_commits.sh`: проверка сообщений коммитов и заголовка Pull Request на соответствие Conventional Commits |
| `lint` | ruff (Python), cppcheck (C++), ShellCheck (Bash), Hadolint (Dockerfile, Dockerfile.streamlit) |
| `build-test-cpp` | CMake Release с `-DFDA_NATIVE=OFF`, юнит-тесты CTest (MPI, 2 процесса), артефакт `cpp-build` |
| `test-python` | pytest (`tests/`) |
| `bench` | `scripts/ci/run_bench.py`: бенчмарк (пресет `quick`), сверка C++ с NumPy, формирование `metrics.csv` |
| `security` | сборка образов, Trivy (файлы репозитория и три образа), гейт на CRITICAL с доступным исправлением, smoke-тест compose и streamlit, Docker Bench for Security, снимок ресурсов контейнеров |
| `release` | только по тегу `vX.Y.Z`: публикация образов analysis, collector-weather и streamlit в GHCR и GitHub Release |
| `deploy` | только по тегу `vX.Y.Z` и при `FDA_DEPLOY_ENABLED=true`: запуск `scripts/deploy.sh` на self-hosted раннере `[self-hosted, fda-deploy]` в окружении `production`, деплой `mongo` и `streamlit` с healthcheck и откатом |
| `windows-dist` | сборка Windows-дистрибутива (MSVC, MS-MPI, PyInstaller), проверка `fda-cli info`, упаковка артефакта `windows-dist` и `FDA-Analyzer-X.Y.Z-windows-x64.zip` |

Пайплайн запускается на каждый push в `main`, на Pull Request и по тегам `v*.*.*`.

Артефакты прогона:
- `cpp-build` — собранная библиотека и лог тестов;
- `metrics` — `metrics.csv` и `benchmark_*.csv`;
- `security-reports` — отчёты Trivy, Docker Bench и `container_stats.csv`;
- `windows-dist` — Windows-дистрибутив (`FDA-Analyzer.exe`, `fda-cli.exe`, DLL, примеры и результаты автора).

Версии сторонних GitHub Actions закреплены. После компрометации тегов `aquasecurity/trivy-action` в марте 2026 года используется проверенная версия `v0.36.0`.

### GitLab CI/CD (`.gitlab-ci.yml`)

Добавлен эквивалентный пайплайн для GitLab CI со стадиями `lint → build → bench → security → release → deploy`:
- `lint`: `commit-lint` (в MR), Ruff, cppcheck, ShellCheck, Hadolint (включая `Dockerfile.streamlit`);
- `build`: сборка C++ (`-DFDA_NATIVE=OFF`) с тестами CTest/MPI и `pytest`;
- `bench`: бенчмарк и формирование `metrics.csv`;
- `security`: Docker-in-Docker, сборка трёх образов, Trivy (fs и образы), гейт на CRITICAL, smoke-тест `mongo`/`analysis`/`streamlit` и Docker Bench for Security (без `sudo`);
- `release`: по тегу `vX.Y.Z` — публикация образов в GitLab Container Registry и создание GitLab Release;
- `deploy`: ручной запуск по тегу при `FDA_DEPLOY_ENABLED=true` на runner с тегом `fda-deploy` (окружение `production`).

## Выпуск релиза

1. Обновить `CHANGELOG.md`: в разделе `## [X.Y.Z] - ГГГГ-ММ-ДД` перечислить изменения. Этот раздел станет текстом релиза.
2. Убедиться, что последний прогон CI на `main` зелёный.
3. Создать и отправить аннотированный тег:

   ```powershell
   git tag -a v1.0.0 -m "Release v1.0.0"
   git push origin v1.0.0
   ```

   В Linux, macOS и Git Bash то же делает `scripts/release.sh 1.0.0` (дополнительно проверяет чистоту дерева и наличие раздела в CHANGELOG).
4. Job `release` опубликует образы `ghcr.io/<владелец>/flight-delay-analysis:X.Y.Z`, `ghcr.io/<владелец>/flight-delay-collector:X.Y.Z` и `ghcr.io/<владелец>/flight-delay-streamlit:X.Y.Z`, создаст GitHub Release и приложит `metrics.csv`, отчёты безопасности и `libaviation_analysis.so`. Если в настройках репозитория задана переменная `FDA_DEPLOY_ENABLED=true`, после `release` автоматически запускается job `deploy`, который развернёт версию `X.Y.Z` (`mongo` и `streamlit`) на self-hosted раннере (см. раздел «Деплой на self-hosted runner»).
5. Windows-дистрибутив собирается автоматически в job `windows-dist` и прикрепляется к релизу как `FDA-Analyzer-X.Y.Z-windows-x64.zip` (внутри — `FDA-Analyzer.exe`, `fda-cli.exe`, `aviation_analysis.dll`, учебные примеры и результаты автора). При необходимости его можно собрать локально: `python FDA_build_dist.py ...` (см. README).

Если публикация образов завершилась ошибкой доступа, проверьте Settings → Actions → General → Workflow permissions (нужно Read and write). Чтобы образы мог скачать любой пользователь, сделайте пакеты публичными в настройках пакета.

## Деплой на self-hosted runner

Автоматический деплой включается в Settings → Variables репозитория переменной `FDA_DEPLOY_ENABLED=true`. Для защиты используется окружение `production` (Settings → Environments → Required reviewers).

Требования к машине с раннером:
- установлен GitHub Actions self-hosted runner с метками `fda-deploy`;
- установлены Docker и Docker Compose;
- раннер входит в GHCR (`docker login ghcr.io` выполняется в job `deploy`).

Скрипт `scripts/deploy.sh <версия>`:
- читает переменные `FDA_IMAGE_PREFIX` (по умолчанию `ghcr.io/d3m1v/flight-delay`) и `FDA_DEPLOY_DIR` (по умолчанию `~/.fda-deploy`);
- создаёт `~/.fda-deploy/.env` из `.env.example` при первом запуске (при необходимости задайте `FDA_BIND=0.0.0.0` и пароль MongoDB);
- загружает образы `mongo` и `streamlit` с тегом версии;
- запускает `docker compose --profile ui up -d --wait --no-build mongo streamlit`;
- сохраняет текущую версию в `~/.fda-deploy/current_version`;
- при ошибке выводит логи `streamlit` и откатывается на предыдущую версию.

Ручной запуск:
   ```bash
   export FDA_IMAGE_PREFIX="ghcr.io/<владелец>/flight-delay"
   bash scripts/deploy.sh 1.1.0
   ```

## Соответствие DevOps-практикам

| Практика | Реализация |
|---|---|
| Version control | Git, Issues и ветки под задачи (`Closes #N`), Conventional Commits, SemVer-теги `vX.Y.Z`, `CHANGELOG.md`, `CONTRIBUTING.md` |
| IaC | `docker-compose.yml`, `Dockerfile.*`, `.env.example`, `.github/workflows/ci.yml`, `.gitlab-ci.yml` |
| Контейнеризация | multi-stage сборка, непривилегированный пользователь, `read_only`, `cap_drop: ALL`, healthcheck |
| CI | lint, сборка, тесты, бенчмарк и проверки безопасности на каждый push и Pull Request (GitHub Actions и GitLab CI) |
| CD | публикация образов в GHCR / GitLab Container Registry, GitHub Release / GitLab Release и автоматический/ручной деплой по тегу с healthcheck и откатом |
| Управление секретами | `.env` в `.gitignore`, в Git только `.env.example` без значений; ключ `RAPIDAPI_KEY` в CI не нужен (реальный сбор данных там не выполняется); публикация образов через встроенный `GITHUB_TOKEN`; поиск секретов в Trivy |
| Артефакты | `metrics.csv`, отчёты Trivy и Docker Bench, `libaviation_analysis.so` |
| Сканирование уязвимостей | Trivy (файлы, образы), Docker Bench for Security |
| Мониторинг и логирование | healthcheck, ротация логов контейнеров (`json-file`, 10 МБ × 3), снимок `docker stats` в `container_stats.csv`, модуль `python/FDA_logging.py` (`FDA_LOG_LEVEL`, `FDA_LOG_JSON`) |
| Документирование | `README.md`, `DEVOPS.md`, `CHANGELOG.md`, `CONTRIBUTING.md` |

## Отличия реализации от плана

План согласован с преподавателем как ориентир; итоговая реализация отличается:

1. **Период и объём данных.** 180 дней (1 мая – 28 октября 2026), около 300 тысяч записей вместо года и около 500 тысяч рейсов (ограничение глубины архива AeroDataBox).
2. **Платформы.** Библиотека для Windows (`aviation_analysis.dll`, MSVC) собирается локально и входит в `FDA-Analyzer.exe`. Linux-версия (`libaviation_analysis.so`) собирается в CI и Docker с `-DFDA_NATIVE=OFF` (без `-march=native`), чтобы работать на любом x86-64 процессоре.
3. **Базы данных.** Погода хранится в `aviation_weather`, рейсы — в отдельной БД `aviation_flights`.

## Известные ограничения

- Hadolint выдаёт предупреждения DL3008 (закрепление версий пакетов в `apt-get`); они не блокируют пайплайн.
- В CI не выполняется реальный сбор данных из AeroDataBox: проверяется только запуск контейнеров и загрузка библиотеки.
- Job `deploy` требует настроенного self-hosted раннера с меткой `fda-deploy` и переменной `FDA_DEPLOY_ENABLED=true`; по умолчанию деплой не выполняется.
- Автоматический деплой поднимает только `mongo` и `streamlit` (веб-интерфейс); сборщики и анализатор запускаются вручную/по требованию.
- Пайплайн `.gitlab-ci.yml` требует наличия проекта в GitLab и (для стадии `deploy`) зарегистрированного runner с тегом `fda-deploy`.
