import os
import sys

from loguru import logger


def configure_logging() -> None:
    logger.remove()
    level = os.getenv("LOG_LEVEL", "INFO")
    logger.add(sys.stderr, level=level)
