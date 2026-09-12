from app.models.gateway import ModelGateway


def test_gateway_has_default_configuration():
    gateway = ModelGateway()

    assert "ollama" in gateway.providers
    assert gateway.run_logger is not None