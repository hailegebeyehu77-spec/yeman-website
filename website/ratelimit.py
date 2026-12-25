"""A small fixed-window rate limiter on top of Django's cache."""

from django.core.cache import cache


def register_attempt(bucket, identifier, window_seconds):
    """Count one attempt for ``identifier`` and return the running total.

    The counter starts when the first attempt in a window arrives and
    expires ``window_seconds`` later; ``incr`` does not extend it.
    """
    key = f"ratelimit:{bucket}:{identifier}"
    cache.add(key, 0, timeout=window_seconds)
    try:
        return cache.incr(key)
    except ValueError:
        # The key expired between add() and incr(): start a new window.
        cache.add(key, 0, timeout=window_seconds)
        return cache.incr(key)
