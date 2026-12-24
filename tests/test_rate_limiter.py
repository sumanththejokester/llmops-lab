import pytest

from app.core.rate_limiter import RateLimiter


def test_rate_limiter_rejects_invalid_max_requests():
    with pytest.raises(ValueError):
        RateLimiter(
            max_requests=0,
            window_seconds=60,
        )


def test_rate_limiter_rejects_invalid_window():
    with pytest.raises(ValueError):
        RateLimiter(
            max_requests=1,
            window_seconds=0,
        )


def test_rate_limiter_allows_requests_within_limit():
    limiter = RateLimiter(
        max_requests=2,
        window_seconds=60,
    )

    limiter.acquire()
    limiter.acquire()

    assert len(limiter._requests) == 2


def test_rate_limiter_reset_clears_requests():
    limiter = RateLimiter(
        max_requests=2,
        window_seconds=60,
    )

    limiter.acquire()
    limiter.acquire()

    limiter.reset()

    assert len(limiter._requests) == 0
    
def test_rate_limiter_expires_old_requests(monkeypatch):
    current_time = [0.0]

    monkeypatch.setattr(
        "app.core.rate_limiter.time.monotonic",
        lambda: current_time[0],
    )

    limiter = RateLimiter(
        max_requests=1,
        window_seconds=10,
    )

    limiter.acquire()

    assert len(limiter._requests) == 1

    current_time[0] = 11.0

    limiter.acquire()

    assert len(limiter._requests) == 1


def test_rate_limiter_has_bounded_wait(monkeypatch):
    current_time = [0.0]
    monkeypatch.setattr(
        "app.core.rate_limiter.time.monotonic",
        lambda: current_time[0],
    )
    limiter = RateLimiter(max_requests=1, window_seconds=60)
    limiter.acquire()

    with pytest.raises(TimeoutError, match="within 5.0s"):
        limiter.acquire(max_wait_seconds=5)
