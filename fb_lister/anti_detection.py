"""Anti-detection: human-like delays and behaviour simulation."""

import random
import time

from .config import TIMING


def random_delay(min_s: float | None = None, max_s: float | None = None):
    """Sleep for a random duration with a normal-ish distribution."""
    lo = min_s if min_s is not None else TIMING["between_actions_min"]
    hi = max_s if max_s is not None else TIMING["between_actions_max"]
    mean = (lo + hi) / 2
    std = (hi - lo) / 4
    delay = max(lo, min(hi, random.gauss(mean, std)))
    time.sleep(delay)


def listing_delay():
    """Delay between two consecutive listing operations."""
    random_delay(TIMING["between_listings_min"], TIMING["between_listings_max"])


def session_break():
    """Long break every N listings — simulates human stepping away."""
    random_delay(TIMING["session_break_min"], TIMING["session_break_max"])


def random_scroll(page):
    """Scroll the page randomly to look human."""
    amount = random.randint(100, 400) * random.choice([-1, 1])
    page.mouse.wheel(0, amount)
    random_delay(0.5, 1.5)


def hover_then_click(page, locator):
    """Hover over an element briefly before clicking — mimics real mouse behaviour."""
    locator.hover()
    random_delay(0.2, 0.6)
    locator.click()
    random_delay(0.5, 1.2)
