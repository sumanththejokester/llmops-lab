import time
from collections import deque
from threading import Lock


class RateLimiter:
    """Simple in-memory sliding-window rate limiter."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
    ):
        if max_requests <= 0:
            raise ValueError("max_requests must be positive.")

        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive.")

        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: deque[float] = deque()
        self._lock = Lock()

    def acquire(self, max_wait_seconds: float | None = None) -> None:
        """Reserve a request slot, never waiting beyond the optional bound."""
        started = time.monotonic()
        while True:
            with self._lock:
                now = time.monotonic()
                while self._requests and now - self._requests[0] >= self.window_seconds:
                    self._requests.popleft()

                if len(self._requests) < self.max_requests:
                    self._requests.append(now)
                    return

                sleep_for = max(self.window_seconds - (now - self._requests[0]), 0)

            elapsed = now - started
            if max_wait_seconds is not None and elapsed + sleep_for > max_wait_seconds:
                raise TimeoutError(
                    f"Rate-limit slot unavailable within {max_wait_seconds:.1f}s."
                )
            time.sleep(sleep_for)

    def reset(self) -> None:
        """Clear the current request window."""
        with self._lock:
            self._requests.clear()
