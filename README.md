# Flight Delays Analysis

[![CI](https://github.com/d3m1v/FDA_UKPO/actions/workflows/ci.yml/badge.svg)](https://github.com/d3m1v/FDA_UKPO/actions/workflows/ci.yml)

Распределённая система сбора, хранения и высокопроизводительного анализа авиационно-метеорологических данных.

Проект изучает, как погода влияет на задержки и отмены рейсов в аэропортах **Пулково (ULLI)** и **Шереметьево (UUEE)**.
Период исследования: 1 мая – 28 октября 2026 года (180 дней).

Проект выполнен как единая работа по двум дисциплинам: «Наука о данных и анализ больших объёмов информации» (анализ, C++ ядро, интерфейс)
и «Управление конфигурацией программного обеспечения» (контейнеризация, CI/CD, релизы; см. [DEVOPS.md](DEVOPS.md)).

## Возможности

- **Сбор данных**: рейсы (AeroDataBox) и погода (Open-Meteo, METAR Iowa Mesonet) сохраняются в MongoDB.
- **Анализ**: почасовой датасет, статические и скользящие корреляции Пирсона (окна 24 и 168 часов) между погодой и долей задержек, отменами, средней задержкой.
- **Высокопроизводительное ядро** на C++ (OpenMP, SIMD, MPI) с вызовом из Python через `ctypes`; есть чисто Python/NumPy-эталон для сверки.
- **Бенчмарк**: сравнение C++, NumPy и чистого Python по времени, ускорению и точности.
- **Графики и отчёты** (`.png`, `.pdf`, `.svg`).
- **Графическое приложение FDA Analyzer** (Tkinter + matplotlib) с импортом собственных CSV и сборка в `.exe` (PyInstaller).
- **Docker и CI/CD**: контейнеры для MongoDB, сборщиков, анализатора и Streamlit; пайплайны GitHub Actions (`.github/workflows/ci.yml`) и GitLab CI (`.gitlab-ci.yml`) с тестами, бенчмарком, сканированием уязвимостей, автосборкой Windows-дистрибутива, релизом по тегу и деплоем на self-hosted runner с откатом.
- **Веб-интерфейс на Streamlit** (`FDA_streamlit_app.py`) для просмотра результатов и графиков в браузере (запускается в Docker, порт `8501`).

## Структура репозитория

```
├── cpp/                       C++ библиотека aviation_analysis (CMake)
│   ├── include/               заголовок aviation_analysis.h
│   ├── src/                   реализация (скользящая корреляция, предобработка)
│   └── tests/                 юнит-тесты ядра (CTest + MPI)
├── python/                    сборщики данных, анализ, графики, GUI, сборка дистрибутива
├── dataset/                   синтетические примеры датасетов для проверки анализа
├── structure/                 диаграммы архитектуры (draw.io, UML)
├── tests/                     дымовые тесты Python-части (pytest)
├── scripts/                   скрипты CI, деплоя и выпуска релиза
├── .github/workflows/         пайплайн CI/CD (ci.yml)
├── .gitlab-ci.yml             пайплайн GitLab CI/CD
├── Dockerfile.analysis        образ анализатора (C++ + Python)
├── Dockerfile.collector       образ сборщиков данных
├── docker-compose.yml         MongoDB, сборщики, анализатор и Streamlit
├── .env.example               шаблон переменных окружения
├── requirements.txt           зависимости Python
├── CHANGELOG.md               
├── Dockerfile.streamlit       образ веб-интерфейса Streamlit
├── requirements-streamlit.txt зависимости Streamlit
├── CONTRIBUTING.md            
├── DEVOPS.md                  описание DevOps-практик
└── README.md
```

### Модули Python (`python/`)

| Файл | Назначение |
|---|---|
| `FDA_weather_data_collection.py` | Сбор погоды (Open-Meteo, METAR) → MongoDB, экспорт в CSV |
| `FDA_flights_data_collection.py` | Сбор рейсов через AeroDataBox (RapidAPI) → MongoDB |
| `FDA_main_analyzer.py` | Головной расчёт: почасовой датасет и корреляции (C++ или Python) |
| `FDA_pipeline.py` | Запуск анализа на данных пользователя, служебные пути |
| `FDA_import.py` | Импорт собственных CSV в почасовой датасет |
| `FDA_results.py` | Чтение и пересчёт результатов |
| `FDA_results_plots.py` | Построение графиков по результатам |
| `FDA_bench.py` | Бенчмарк C++ и Python |
| `FDA_desktop_app.py` | Графический интерфейс (3 вкладки: анализ, результаты, производительность) |
| `FDA_build_dist.py` | Сборка дистрибутива `FDA-Analyzer.exe` |
| `FDA_logging.py` | Единая настройка логирования (`FDA_LOG_LEVEL`, `FDA_LOG_JSON`) |
| `FDA_streamlit_app.py` | Веб-интерфейс на Streamlit (запуск в контейнере, профиль `ui`) |
| `FDA_web_app.py` | Точка входа GUI и CLI (`analyze`, `plots`, `bench`, `examples`, `info`, `worker`) |

Схема взаимодействия модулей: [`structure/diagram.png`](structure/diagram.png) (исходник для draw.io: `structure/diagram.drawio`).

![Архитектура](structure/diagram.png)

## Требования

- Python 3.9+ и пакеты из `requirements.txt` (Tkinter входит в стандартную поставку Python); для сборки `.exe` дополнительно `pyinstaller`
- Компилятор C++14, CMake ≥ 3.20, OpenMP и MPI (MS-MPI / OpenMPI) — только для сборки C++ библиотеки
- MongoDB — только для сбора данных и расчёта по собранным данным (не нужна для работы с CSV из `dataset/`)
- Docker и Docker Compose — только для запуска в контейнерах

```bash
pip install -r requirements.txt
```

## Сборка C++ библиотеки

```bash
cd cpp
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release     # юнит-тесты
```

В результате появляется `aviation_analysis.dll` (Windows) или `libaviation_analysis.so` (Linux). Анализатор ищет библиотеку автоматически; путь можно задать ключом `--lib`. Если библиотеки нет, используется Python-бэкенд.

По умолчанию библиотека оптимизируется под процессор сборочной машины (`-march=native`). Для переносимой сборки, которая должна работать на других компьютерах (так собираются Docker-образы и релизный `.so`), добавьте `-DFDA_NATIVE=OFF`:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DFDA_NATIVE=OFF
```

## Быстрый старт

Самый простой путь — попробовать приложение на примерах из `dataset/` (данные синтетические, не реальные):

```bash
cd python
python FDA_desktop_app.py
```

На вкладке «Анализ своих данных» выберите `dataset/example_hourly.csv` (один файл, строка = час) либо набор `example_weather.csv` + `example_flights.csv` (+ `example_metar.csv`). Форматы столбцов описаны в [`dataset/README_examples.txt`](dataset/README_examples.txt).

## Запуск в Docker

```bash
cp .env.example .env                  # PowerShell: Copy-Item .env.example .env
# в .env задайте пароль MongoDB (только буквы и цифры) и RAPIDAPI_KEY
docker compose up -d --wait mongo
docker compose --profile collect run --rm collector-weather
docker compose --profile collect run --rm collector-flights
docker compose --profile analyze run --rm analysis --airport ULLI --windows 24,168
docker compose --profile ui up -d --wait streamlit
# интерфейс будет доступен по адресу http://localhost:8501
bash scripts/deploy.sh 1.1.0
# деплой версии на настроенный сервер (см. DEVOPS.md)
```

Результаты появляются в `./results`, графики в `./plots`. Подробности, состав контейнеров и описание CI/CD: [DEVOPS.md](DEVOPS.md).

## Полный цикл на реальных данных

Все команды запускаются из папки `python/`.

**1. Настройка окружения**

```bash
export RAPIDAPI_KEY=...                       # ключ AeroDataBox; не хранить в коде и не коммитить
export MONGO_URI=mongodb://localhost:27017    # либо MONGO_HOST=<имя хоста>; по умолчанию localhost
```

**2. Сбор данных**

```bash
python FDA_weather_data_collection.py --dry-run    # только план
python FDA_weather_data_collection.py              # скачать погоду и импортировать в MongoDB
python FDA_flights_data_collection.py --dry-run    # план и оценка расхода units API
python FDA_flights_data_collection.py              # скачать рейсы и импортировать в MongoDB
```

Сырые ответы кэшируются в `raw_weather/` и `raw_aerodatabox/` (в Git не попадают). Ключ `--import-only` пересобирает MongoDB из кэша.

**3. Анализ**

```bash
python FDA_main_analyzer.py                                  # оба аэропорта, окна 24 и 168 часов
python FDA_main_analyzer.py --airport ULLI --windows 24,72   # свой аэропорт и окна
python FDA_main_analyzer.py --backend python                 # без C++ библиотеки
python FDA_main_analyzer.py --verify                         # сверить C++ и Python-эталон
```

Результаты сохраняются в `results/` (`hourly_dataset_*.csv`, `correlations_static_*.csv`, `rolling_*.csv`, `run_info.json`). Дополнительные ключи: `--direction`, `--delay-field`, `--min-flights`, `--exclude-cargo`, `--include-codeshare`.

**4. Графики**

```bash
python FDA_results_plots.py --results-dir results --format png
```

Графики сохраняются в `plots/`. Доступные виды: `static`, `rolling`, `summary`, `binned`, `flags`, `lag`, `profile`, `daily` (параметр `--only`).

**5. Сборка дистрибутива (Windows)**

```bash
pip install pyinstaller
python FDA_build_dist.py --lib ..\cpp\build\Release\aviation_analysis.dll ^
                         --author-results results --author-benchmark benchmarks\benchmark_XXXX.csv
```

Результат: `dist/FDA-Analyzer/` и `dist/FDA-Analyzer.zip`. Для проверки путей без PyInstaller используйте `--dry-run`.
В CI дистрибутив собирается автоматически в job `windows-dist` и прикрепляется к релизу как `FDA-Analyzer-X.Y.Z-windows-x64.zip`. Локальная сборка ниже нужна для проверки или ручной сборки вне CI.

## Данные

| Источник | Что даёт |
|---|---|
| [AeroDataBox](https://rapidapi.com/aedbx-aedbx/api/aerodatabox) (RapidAPI) | Расписание и фактическое время рейсов ULLI и UUEE |
| [Open-Meteo Archive](https://open-meteo.com/) | Температура, влажность, осадки, снегопад, ветер и порывы, облачность |
| [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/) (METAR) | Видимость и нижняя граница облаков |

Файлы в `dataset/` — **синтетические примеры** для знакомства с форматами, они не отражают реальную статистику.

## Ограничения

Корреляция не доказывает причинность; почасовые наблюдения автокоррелированы, поэтому значимость скользящих корреляций следует интерпретировать осторожно.

## Статус

Доступны графический интерфейс на Tkinter (`FDA_desktop_app.py`) и веб-интерфейс на Streamlit (`FDA_streamlit_app.py`, запускается в Docker).
История изменений: [CHANGELOG.md](CHANGELOG.md). Правила работы с репозиторием: [CONTRIBUTING.md](CONTRIBUTING.md).
