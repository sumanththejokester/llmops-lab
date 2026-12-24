from app.models.rate_limits import build_rate_limiters


def test_build_rate_limiters_configures_openrouter():
    limiters = build_rate_limiters()

    assert "openrouter" in limiters
    assert len(limiters["openrouter"]) == 2

    per_minute, per_day = limiters["openrouter"]

    assert per_minute.max_requests == 20
    assert per_minute.window_seconds == 60

    assert per_day.max_requests == 50
    assert per_day.window_seconds == 24 * 60 * 60