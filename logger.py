"""Classe Logger: registra falhas no arquivo error.log."""
import logging
from config import LOG_FILE


class Logger:
    def __init__(self, path=LOG_FILE):
        self._logger = logging.getLogger("amor_de_quatro_patas")
        self._logger.setLevel(logging.ERROR)
        if not self._logger.handlers:
            handler = logging.FileHandler(path, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
            self._logger.addHandler(handler)

    def error(self, mensagem, exc=None):
        self._logger.error(mensagem, exc_info=exc if exc else False)


log = Logger()
