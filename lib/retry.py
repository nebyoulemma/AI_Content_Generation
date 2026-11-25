"""Retry and error classification utilities for external provider calls."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class ProviderError(Exception):
    """Base error for provider calls."""


class PermanentProviderError(ProviderError):
    """Non-retryable error (e.g., invalid credentials, 401/403, missing model)."""


class RetryableProviderError(ProviderError):
    """Transient error (e.g., 429 rate limit, 5xx, network timeout)."""


def with_retry(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 2.0,
    max_delay: float = 20.0,
    on_retry: Callable[[int, Exception, float], None] | None = None,
) -> T:
    """Execute fn with exponential backoff for RetryableProviderError."""
    attempt = 0
    while True:
        attempt += 1
        try:
            return fn()
        except PermanentProviderError:
            raise
        except RetryableProviderError as exc:
            if attempt >= max_attempts:
                raise
            delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
            if on_retry:
                on_retry(attempt, exc, delay)
            time.sleep(delay)
