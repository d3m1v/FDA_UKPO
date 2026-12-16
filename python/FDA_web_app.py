# --- FDA_web_app.py ---
"""
FDA Analyzer: точка входа приложения.

    FDA_web_app.py                       окно приложения (три режима: анализ своих данных, результаты, производительность)
    FDA_web_app.py analyze ...           анализ своих CSV из командной строки
    FDA_web_app.py plots ...             сохранить графики по папке результатов (PNG)
    FDA_web_app.py bench ...             сравнение C++ и Python
    FDA_web_app.py examples --out DIR    создать учебные CSV (синтетические)
    FDA_web_app.py info                  какие библиотеки найдены
Служебная команда worker запускается самим приложением (бенчмарк при разном числе потоков OpenMP).
"""
import argparse
import io
import os
import sys
from datetime import date
from pathlib import Path


def _ensure_streams():
    """Оконное приложение (PyInstaller, console=False) стартует без stdout/stderr: print не должен падать."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, io.StringIO())
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # консоль Windows: русский текст
        except (AttributeError, ValueError):
            pass


def csv_ints(text):
    return [int(x) for x in str(text).replace(";", ",").split(",") if x.strip()]


# ==============================================================================
def cmd_gui(args):
    try:
        import FDA_desktop_app
    except ImportError as e:
        print(f"[ERROR] Не удалось запустить окно: {e}\n"
              f"Для Python нужен tkinter (в установщике python.org он есть). Консольные режимы: analyze, bench, plots.",
              file=sys.stderr)
        return 1
    return FDA_desktop_app.main()


def cmd_analyze(args):
    import FDA_import as I
    import FDA_pipeline as P
    spec = I.DataSpec(kind=args.kind, hourly=args.hourly or "", weather=args.weather or "", flights=args.flights or "",
                      metar=args.metar or "", naive_tz=args.naive_tz, airport=args.airport or "",
                      delay_field=args.delay_field, direction=args.direction,
                      include_codeshare=args.include_codeshare, exclude_cargo=args.exclude_cargo,
                      start=args.start, end=args.end)
    try:
        r = P.run_analysis(spec, args.name, args.out, windows=csv_ints(args.windows), min_flights=args.min_flights,
                           backend_pref=args.backend, lib=args.lib, verify=args.verify)
    except (I.ImportProblem, RuntimeError) as e:
        print(f"[ERROR] {e}")
        return 1
    print(f"\nГрафики: python FDA_web_app.py plots --results-dir \"{r['outdir']}\"")
    return 0


def cmd_plots(args):
    import FDA_results_plots as RP
    argv = []
    if args.results_dir:
        argv += ["--results-dir", args.results_dir]
    if args.output_dir:
        argv += ["--output-dir", args.output_dir]
    argv += ["--targets", args.targets, "--only", args.only, "--dpi", str(args.dpi)]
    if args.windows:
        argv += ["--windows", args.windows]
    return RP.main(argv)


def cmd_bench(args):
    import FDA_bench as B
    import FDA_pipeline as P
    preset = dict(B.PRESETS[args.preset])
    cfg = B.BenchConfig(sizes=csv_ints(args.sizes) if args.sizes else preset["sizes"],
                        windows=csv_ints(args.windows) if args.windows else preset["windows"],
                        repeats=args.repeats or preset["repeats"],
                        threads=csv_ints(args.threads) if args.threads else [],
                        impls=[i for i in B.IMPLS if not (i == "python" and args.no_pure)],
                        lib=args.lib)
    if args.pure_limit:
        cfg.pure_python_limit = args.pure_limit

    def progress(msg, frac):
        print(f"[{100 * frac:3.0f}%] {msg}", flush=True)

    try:
        records, meta = B.run_benchmark(cfg, progress)
    except RuntimeError as e:
        print(f"[ERROR] {e}")
        return 1
    out = Path(args.out) if args.out else P.app_home() / "benchmarks"
    path = B.save_results(records, meta, out)
    import pandas as pd
    print("\n" + B.text_report(pd.DataFrame(records, columns=B.RECORD_FIELDS), meta))
    print(f"\n[OK] Результаты: {path}")
    return 0


def cmd_examples(args):
    import FDA_import as I
    names = I.write_examples(args.out, days=args.days)
    print(f"[OK] Учебные (синтетические) файлы в {Path(args.out).resolve()}: " + ", ".join(names))
    return 0


def cmd_info(args):
    import FDA_bench as B
    import FDA_pipeline as P
    cpp, reason = B.load_cpp(args.lib)
    print(f"Приложение: {P.app_dir()}")
    print(f"Рабочая папка пользователя: {P.app_home()}")
    print(f"Результаты автора: {P.author_results_dir() or 'не найдены (положите results/ автора в data/author_results)'}")
    print(f"C++ библиотека: {cpp.path if cpp else 'не загружена - ' + str(reason)}")
    print(f"Потоков OpenMP по умолчанию: {B.default_threads()}")
    return 0


def cmd_worker(args):
    import FDA_bench as B
    return B.worker_main(args.config)


# ==============================================================================
def build_parser():
    p = argparse.ArgumentParser(prog="FDA_web_app", description="FDA Analyzer: погода и задержки рейсов")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("FDA_desktop_app", help="окно приложения (по умолчанию)").set_defaults(func=cmd_gui)

    a = sub.add_parser("analyze", help="анализ своих CSV")
    a.add_argument("--kind", choices=["hourly", "raw"], default="hourly",
                   help="hourly - готовый почасовой CSV; raw - исходные таблицы (погода + рейсы [+ METAR])")
    a.add_argument("--hourly"), a.add_argument("--weather"), a.add_argument("--flights"), a.add_argument("--metar")
    a.add_argument("--name", default="MYDATA", help="название набора данных (латиница, цифры, _ -)")
    a.add_argument("--out", help="папка результатов (по умолчанию - в рабочей папке пользователя)")
    a.add_argument("--naive-tz", choices=["UTC", "MSK"], default="UTC", help="часовой пояс времени без указания пояса")
    a.add_argument("--airport", help="ICAO, если в файлах несколько аэропортов")
    a.add_argument("--windows", default="24,168")
    a.add_argument("--min-flights", type=int, default=5)
    a.add_argument("--delay-field", choices=["delay_min", "runway_delay_min"], default="delay_min")
    a.add_argument("--direction", choices=["both", "departure", "arrival"], default="both")
    a.add_argument("--include-codeshare", action="store_true"), a.add_argument("--exclude-cargo", action="store_true")
    a.add_argument("--start", type=date.fromisoformat), a.add_argument("--end", type=date.fromisoformat)
    a.add_argument("--backend", choices=["auto", "hpc", "python"], default="auto")
    a.add_argument("--lib"), a.add_argument("--verify", action="store_true")
    a.set_defaults(func=cmd_analyze)

    g = sub.add_parser("plots", help="сохранить графики (PNG)")
    g.add_argument("--results-dir"), g.add_argument("--output-dir")
    g.add_argument("--targets", default="mean_delay_min,cancel_rate,delayed15_share")
    g.add_argument("--only", default="static,rolling,summary,binned,flags,lag,profile,daily")
    g.add_argument("--windows"), g.add_argument("--dpi", type=int, default=200)
    g.set_defaults(func=cmd_plots)

    b = sub.add_parser("bench", help="сравнение C++ и Python")
    b.add_argument("--preset", choices=["quick", "standard", "heavy"], default="standard")
    b.add_argument("--sizes"), b.add_argument("--windows")
    b.add_argument("--repeats", type=int)
    b.add_argument("--threads", help="например 1,2,4,8 - масштабирование C++ по потокам OpenMP")
    b.add_argument("--no-pure", action="store_true", help="не измерять чистый Python")
    b.add_argument("--pure-limit", type=int, help="макс. (n-w+1)*w для чистого Python")
    b.add_argument("--lib"), b.add_argument("--out")
    b.set_defaults(func=cmd_bench)

    e = sub.add_parser("examples", help="создать учебные синтетические CSV")
    e.add_argument("--out", required=True), e.add_argument("--days", type=int, default=45)
    e.set_defaults(func=cmd_examples)

    i = sub.add_parser("info", help="что найдено: библиотека, результаты автора")
    i.add_argument("--lib")
    i.set_defaults(func=cmd_info)

    w = sub.add_parser("worker")
    w.add_argument("--config", required=True)
    w.set_defaults(func=cmd_worker)
    return p


def main(argv=None):
    _ensure_streams()
    if getattr(sys, "frozen", False):
        sys.path.insert(0, str(Path(sys.executable).resolve().parent))
    argv = sys.argv[1:] if argv is None else argv
    parser = build_parser()
    args = parser.parse_args(argv if argv else ["FDA_desktop_app"])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
