# -*- mode: python ; coding: utf-8 -*-
# Сборка дистрибутива:  python build_dist.py   (она вызывает этот spec и докладывает DLL, данные и README)
# Два exe из одного кода: FDA-Analyzer.exe (окно, без консоли) и fda-cli.exe (консоль: analyze, plots, bench, info).
a = Analysis(
    ['FDA_web_app.py'],
    pathex=['.'],
    binaries=[],
    datas=[],
    hiddenimports=['tkinter', 'tkinter.ttk', 'tkinter.filedialog', 'tkinter.messagebox',
                   'matplotlib.backends.backend_tkagg', 'FDA_desktop_app', 'FDA_import', 'FDA_pipeline',
                   'FDA_bench', 'FDA_results', 'FDA_results_plots', 'FDA_main_analyzer'],
    excludes=['pymongo', 'scipy', 'IPython', 'jupyter', 'notebook', 'pytest', 'PyQt5', 'PyQt6', 'PySide2', 'PySide6',
              'matplotlib.backends.backend_qt5agg', 'matplotlib.backends.backend_qtagg', 'matplotlib.backends.backend_wx',
              'matplotlib.backends.backend_gtk3', 'matplotlib.backends.backend_webagg'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe_gui = EXE(pyz, a.scripts, [], exclude_binaries=True, name='FDA-Analyzer', console=False)
exe_cli = EXE(pyz, a.scripts, [], exclude_binaries=True, name='fda-cli', console=True)

coll = COLLECT(exe_gui, exe_cli, a.binaries, a.datas, strip=False, upx=False, name='FDA-Analyzer')
