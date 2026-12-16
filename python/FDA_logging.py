"""Единая настройка логирования для FDA-скриптов.

Использование (две строки в начале каждого скрипта):

    from FDA_logging import get_logger
    log = get_logger("fda.collector")
    log.info("Загружено %d записей", n)

Переменные окружения:
    FDA_LOG_LEVEL  DEBUG | INFO | WARNING | ERROR (по умолчанию INFO)
    FDA_LOG_JSON   1 - вывод в JSON (удобно для сбора логов контейнеров)

Сообщения пишутся в ТЕКУЩИЙ sys.stdout, а не в тот поток, который был при создании
логгера. Поэтому вывод по-прежнему можно перехватывать (contextlib.redirect_stdout,
подмена sys.stdout в графическом интерфейсе), как это делалось с print().
"""
import json
import logging
import os
import sys
import time


class _JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)) + "Z",
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


class _StdoutHandler(logging.StreamHandler):
    """Обработчик, который на каждой записи берёт актуальный sys.stdout."""

    def __init__(self):
        logging.Handler.__init__(self)

    @property
    def stream(self):
        return sys.stdout

    def emit(self, record):
        if sys.stdout is None:  # оконное .exe без консоли
            return
        super().emit(record)


def get_logger(name="fda"):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    handler = _StdoutHandler()
    if os.getenv("FDA_LOG_JSON", "0") == "1":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(os.getenv("FDA_LOG_LEVEL", "INFO").upper())
    logger.propagate = False
    return logger
