"""Дымовые тесты Python-части. Не требуют MongoDB, сети и C++ библиотеки."""
import py_compile
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = ROOT / "python"


def test_all_python_files_compile():
    files = sorted(PY.glob("*.py"))
    assert files, "в python/ нет скриптов"
    for f in files:
        py_compile.compile(str(f), doraise=True)


def test_analyzer_cli_help():
    r = subprocess.run(
        [sys.executable, "FDA_main_analyzer.py", "--help"],
        cwd=PY, capture_output=True, text=True, timeout=120,
    )
    assert r.returncode == 0, r.stderr


def test_example_datasets_present():
    assert (ROOT / "dataset" / "example_hourly.csv").exists()
