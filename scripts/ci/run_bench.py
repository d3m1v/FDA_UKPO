#!/usr/bin/env python3
"""Запуск бенчмарка в CI (FDA_bench.py - библиотека без CLI).

Быстрый пресет, без масштабирования по потокам (оно требует воркера FDA_web_app.py).
Падает, если C++ библиотека не загрузилась или результат расходится с NumPy сильнее допуска.
Использование: python scripts/ci/run_bench.py [--lib PATH] [--out DIR] [--preset quick|standard]
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

import FDA_bench as B  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--lib", default=os.getenv("FDA_LIB"))
    p.add_argument("--out", default=str(ROOT / "python" / "benchmarks"))
    p.add_argument("--preset", default="quick", choices=list(B.PRESETS))
    a = p.parse_args()

    pr = B.PRESETS[a.preset]
    cfg = B.BenchConfig(sizes=pr["sizes"], windows=pr["windows"], repeats=pr["repeats"],
                        threads=[], lib=a.lib)
    cpp, reason = B.load_cpp(cfg.lib)
    if cpp is None:
        print(f"C++ библиотека не загружена: {reason}", file=sys.stderr)
        return 1

    records, meta = B.run_benchmark(cfg, progress=lambda m, f: print(f"[{f:4.0%}] {m}"))
    csv_path = B.save_results(records, meta, a.out)
    print("Сохранено:", csv_path)

    bad = [r for r in records if r["impl"] != "python" and r["max_abs_diff"] > B.ATOL]
    if bad:
        print(f"Расхождение с NumPy выше {B.ATOL}: {bad[:3]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
