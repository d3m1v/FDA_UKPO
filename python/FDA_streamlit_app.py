"""Веб-интерфейс Flight Delays Analysis (Streamlit).

Показывает результаты анализа, которые создаёт контейнер analysis:
таблицы из results/*.csv, сводку run_info.json и графики из plots/*.png.
Если результатов ещё нет, показывает пример данных из dataset/.

Запуск вне Docker:   streamlit run FDA_streamlit_app.py
Запуск в Docker:     docker compose --profile ui up -d streamlit   (http://127.0.0.1:8501)
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
RESULTS = Path(os.getenv("FDA_RESULTS_DIR", BASE / "results"))
PLOTS = Path(os.getenv("FDA_PLOTS_DIR", BASE / "plots"))
DATASET = Path(os.getenv("FDA_DATASET_DIR", BASE.parent / "dataset"))
VERSION = os.getenv("FDA_VERSION", "dev")
MAX_ROWS = 2000

st.set_page_config(page_title="Flight Delays Analysis", page_icon="✈️", layout="wide")


@st.cache_data(show_spinner=False)
def load_csv(path: str, mtime: float) -> pd.DataFrame:
    """Читает CSV; mtime входит в ключ кэша, чтобы файл перечитывался при изменении."""
    return pd.read_csv(path)


def list_files(folder: Path, pattern: str):
    return sorted(folder.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True) if folder.is_dir() else []


def show_table(path: Path):
    df = load_csv(str(path), path.stat().st_mtime)
    st.caption(f"{path.name}: {len(df)} строк, {len(df.columns)} столбцов")
    st.dataframe(df.head(MAX_ROWS), use_container_width=True)
    numeric = df.select_dtypes("number").columns.tolist()
    if numeric:
        chosen = st.multiselect("Столбцы для графика", numeric, default=numeric[:1], key=f"cols-{path.name}")
        if chosen:
            st.line_chart(df[chosen].head(MAX_ROWS))
    st.download_button("Скачать CSV", path.read_bytes(), file_name=path.name, mime="text/csv", key=f"dl-{path.name}")


def build_plots():
    """Строит графики командой FDA_results_plots.py (формат png) в каталог plots/."""
    cmd = [sys.executable, "FDA_results_plots.py", "--results-dir", str(RESULTS), "--format", "png"]
    return subprocess.run(cmd, cwd=BASE, capture_output=True, text=True, timeout=600)


st.title("Flight Delays Analysis")
st.caption("Влияние погоды на задержки и отмены рейсов: Пулково (ULLI) и Шереметьево (UUEE)")

csv_files = list_files(RESULTS, "*.csv")
tab_summary, tab_tables, tab_plots, tab_about = st.tabs(["Сводка", "Таблицы", "Графики", "О системе"])

with tab_summary:
    run_info = RESULTS / "run_info.json"
    if run_info.exists():
        st.subheader("Параметры последнего расчёта")
        st.json(json.loads(run_info.read_text(encoding="utf-8")))
    if csv_files:
        st.subheader("Файлы результатов")
        st.table(pd.DataFrame({"файл": [p.name for p in csv_files],
                               "размер, КБ": [round(p.stat().st_size / 1024, 1) for p in csv_files]}))
    else:
        st.info("Результатов анализа пока нет. Запустите расчёт:")
        st.code("docker compose --profile analyze run --rm analysis --airport all --windows 24,168", language="bash")
        examples = list_files(DATASET, "example_hourly.csv")
        if examples:
            st.subheader("Пример данных (синтетический набор из dataset/)")
            show_table(examples[0])

with tab_tables:
    if csv_files:
        selected = st.selectbox("Файл результатов", csv_files, format_func=lambda p: p.name)
        show_table(selected)
    else:
        st.info("В каталоге results/ нет CSV-файлов.")

with tab_plots:
    if st.button("Построить графики по результатам", disabled=not csv_files):
        with st.spinner("Строим графики..."):
            done = build_plots()
        if done.returncode == 0:
            st.success("Графики построены")
        else:
            st.error("Не удалось построить графики")
            st.code((done.stderr or done.stdout)[-2000:])
    images = list_files(PLOTS, "*.png")
    if not images:
        st.info("Графиков пока нет.")
    for image in images[:24]:
        st.image(str(image), caption=image.name)

with tab_about:
    st.write(f"Версия: **{VERSION}**")
    st.write(f"Каталог результатов: `{RESULTS}`")
    st.write(f"Каталог графиков: `{PLOTS}`")
    st.write("Интерфейс только читает результаты; расчёт выполняет контейнер `analysis`.")
