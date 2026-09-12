from app.models.gateway import ModelGateway


def test_unsupported_provider_raises_error():
    gateway = ModelGateway()

    try:
        gateway.generate(
            prompt="hello",
            model="qwen3:4b",
            provider="does-not-exist",
        )
    except ValueError as exc:
        assert "Unsupported provider" in str(exc)
    else:
        raise AssertionError(
            "Expected ValueError"
        )