"""Единая настройка логирования для FDA-скриптов.

Использование:
    from FDA_logging import get_logger
    log = get_logger(__name__)
    log.info("Загружено %d записей", n)

Переменные окружения:
    FDA_LOG_LEVEL  DEBUG | INFO | WARNING | ERROR (по умолчанию INFO)
    FDA_LOG_JSON   1 — вывод в JSON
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


def get_logger(name="fda"):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    handler = logging.StreamHandler(sys.stdout)
    if os.getenv("FDA_LOG_JSON", "0") == "1":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(os.getenv("FDA_LOG_LEVEL", "INFO").upper())
    logger.propagate = False
    return logger
