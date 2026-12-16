"""Тесты модуля логирования FDA_logging."""
import contextlib
import io
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
import FDA_logging  # noqa: E402


def _fresh(name, monkeypatch, **env):
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    logging.getLogger(name).handlers.clear()
    return FDA_logging.get_logger(name)


def test_message_goes_to_stdout(capsys, monkeypatch):
    log = _fresh("fda.test_stdout", monkeypatch)
    log.info("привет")
    out = capsys.readouterr().out
    assert "привет" in out and "INFO" in out


def test_level_from_environment(capsys, monkeypatch):
    log = _fresh("fda.test_level", monkeypatch, FDA_LOG_LEVEL="WARNING")
    log.info("скрыто")
    log.warning("видно")
    out = capsys.readouterr().out
    assert "скрыто" not in out and "видно" in out


def test_json_format(capsys, monkeypatch):
    log = _fresh("fda.test_json", monkeypatch, FDA_LOG_JSON="1")
    log.error("сбой")
    record = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert record["level"] == "ERROR" and record["msg"] == "сбой"


def test_redirect_stdout_still_captures(monkeypatch):
    """Перехват stdout (как в GUI) должен работать и после создания логгера."""
    log = _fresh("fda.test_redirect", monkeypatch)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        log.info("в буфер")
    assert "в буфер" in buffer.getvalue()
