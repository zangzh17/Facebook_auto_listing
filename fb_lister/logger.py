"""Logging setup — file handler (DEBUG) + console handler (INFO) + screenshot helper."""

import logging
import os
from datetime import datetime

from .config import LOG_DIR, SCREENSHOT_DIR


def setup_logger(name: str = "fb_lister") -> logging.Logger:
    os.makedirs(LOG_DIR, exist_ok=True)
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if logger.handlers:  # avoid duplicate handlers on repeated calls
        return logger

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", datefmt="%H:%M:%S")

    fh = logging.FileHandler(
        os.path.join(LOG_DIR, f"{datetime.now():%Y-%m-%d}.log"), encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


def screenshot(page, product_id: str, tag: str = "pre_publish") -> str:
    """Save a screenshot for auditing. Returns the file path."""
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    path = os.path.join(SCREENSHOT_DIR, f"{product_id}_{tag}_{datetime.now():%Y%m%d_%H%M%S}.png")
    page.screenshot(path=path, full_page=False)
    return path
