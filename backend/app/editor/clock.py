"""Clock for editor sessions. Tests replace this; cleanup still uses wall time."""

from __future__ import annotations

import time


def now() -> float:
    return time.time()
