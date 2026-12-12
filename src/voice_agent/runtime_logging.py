"""Keep diagnostic file/console writes off the real-time event loop."""

import sys

from loguru import logger


def configure_runtime_logging():
    logger.remove()
    logger.add(sys.stderr, level="INFO", enqueue=True, backtrace=False, diagnose=False)
