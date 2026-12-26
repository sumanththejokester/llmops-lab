import pytest

from app.security.network import validate_remote_url
from app.observability.metrics import increment, render


def test_ssrf_validator_blocks_local_and_allows_public_hostname(monkeypatch):
    with pytest.raises(ValueError):
        validate_remote_url("http://127.0.0.1:8000/")
    with pytest.raises(ValueError):
        validate_remote_url("file:///etc/passwd")
    monkeypatch.setattr("app.security.network.socket.getaddrinfo", lambda *args, **kwargs: [(None, None, None, None, ("93.184.216.34", 80))])
    assert validate_remote_url("https://example.com/path") == "https://example.com/path"


def test_metrics_labels_are_bounded():
    increment("llmops_security_denials_total", {"outcome": "denied", "user_id": "must-not-appear"})
    output = render()
    assert "llmops_security_denials_total" in output
    assert "user_id" not in output
