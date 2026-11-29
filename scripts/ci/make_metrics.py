#!/usr/bin/env python3
"""Собирает metrics.csv из результатов CI: время сборки, итог ctest, бенчмарк."""
import argparse
import csv
import glob
import os
import re


def parse_ctest(path):
    if not path or not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"(\d+)% tests passed, (\d+) tests failed out of (\d+)", text)
    if not m:
        return {}
    total, failed = int(m.group(3)), int(m.group(2))
    return {"ctest_total": total, "ctest_failed": failed, "ctest_passed": total - failed}


def parse_bench(search_dir):
    files = glob.glob(os.path.join(search_dir, "**", "benchmark_*.csv"), recursive=True)
    if not files:
        return {}
    latest = max(files, key=os.path.getmtime)
    with open(latest, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = {"bench_file": os.path.basename(latest), "bench_rows": len(rows)}
    if not rows:
        return out
    for col in rows[0].keys():
        try:
            vals = [float(r[col]) for r in rows]
        except (ValueError, TypeError, KeyError):
            continue
        out[f"bench_{col}_mean"] = round(sum(vals) / len(vals), 4)
        out[f"bench_{col}_max"] = round(max(vals), 4)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--build-seconds", type=float, default=None)
    p.add_argument("--ctest-log", default=None)
    p.add_argument("--search-dir", default="python")
    p.add_argument("--commit", default=os.getenv("GITHUB_SHA", ""))
    p.add_argument("--ref", default=os.getenv("GITHUB_REF_NAME", ""))
    p.add_argument("-o", "--output", default="metrics.csv")
    a = p.parse_args()

    metrics = {"commit": a.commit[:12], "ref": a.ref}
    if a.build_seconds is not None:
        metrics["cpp_build_seconds"] = a.build_seconds
    metrics.update(parse_ctest(a.ctest_log))
    metrics.update(parse_bench(a.search_dir))

    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value"])
        for k, v in metrics.items():
            w.writerow([k, v])
    print(f"Записано {len(metrics)} метрик в {a.output}")


if __name__ == "__main__":
    main()
