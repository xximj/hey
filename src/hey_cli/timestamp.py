"""Short timestamp formatting for hey CLI."""

import time


def short_ts(epoch: int | float | None = None) -> str:
    """Format a timestamp in short format. Uses current time if epoch is None."""
    t = time.localtime(epoch) if epoch is not None else time.localtime()
    return time.strftime("%y-%m-%d-%H:%M:%S", t)
