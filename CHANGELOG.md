# Changelog

Формат: [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/), версионирование: [SemVer](https://semver.org/lang/ru/).

## [Unreleased]

## [1.0.0] - 2026-11-29
### Added
- Сбор погоды (Open-Meteo, METAR) и рейсов (AeroDataBox) в MongoDB.
- C++14 ядро (OpenMP, SIMD, MPI): скользящая корреляция Пирсона, вызов из Python через ctypes.
- Анализатор, графики, бенчмарк, десктопное приложение FDA Analyzer (Tkinter), сборка `.exe`.
- Контейнеризация: `Dockerfile.analysis`, `Dockerfile.collector`, `docker-compose.yml`, `.env.example`.
- CI/CD на GitHub Actions: lint, build, test, bench, security (Trivy, Docker Bench), release.
- Единое логирование `FDA_logging.py`, сбор метрик `metrics.csv`.
