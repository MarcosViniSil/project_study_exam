import logging
import os
from datetime import datetime
from pathlib import Path


class DailyLogger:
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False

        self.current_date = None
        self.file_handler = None

        self._configure_logger()

    def _configure_logger(self):
        today = datetime.now().strftime("%Y-%m-%d")

        if self.current_date == today and self.file_handler:
            return

        if self.file_handler:
            self.logger.removeHandler(self.file_handler)
            self.file_handler.close()
            self.file_handler = None

        log_dir = Path("../logs") / today
        log_dir.mkdir(parents=True, exist_ok=True)

        log_file = log_dir / f"{self.name}.log"

        self.file_handler = logging.FileHandler(
            log_file,
            encoding="utf-8"
        )

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | "
                "%(funcName)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        self.file_handler.setFormatter(formatter)
        self.logger.addHandler(self.file_handler)
        self.current_date = today

    def _log(self, level: int, message: str, exc_info=False):
        self._configure_logger()
        self.logger.log(level, message, exc_info=exc_info)

    def debug(self, message: str):
        self._log(logging.DEBUG, message)

    def info(self, message: str):
        self._log(logging.INFO, message)

    def warning(self, message: str):
        self._log(logging.WARNING, message)

    def error(self, message: str):
        self._log(logging.ERROR, message)

    def exception(self, message: str):
        self._log(logging.ERROR, message, exc_info=True)

logger = DailyLogger("video_study")