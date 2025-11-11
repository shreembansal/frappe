from __future__ import annotations

import logging
from typing import Optional


def configure_default_logging(level: int = logging.INFO) -> None:
    """Configure a sensible default logging configuration for CLI usage."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Return a module-scoped logger."""
    return logging.getLogger(name or __name__)
