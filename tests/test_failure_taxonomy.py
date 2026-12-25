from app.models.errors import (
    AuthenticationError, AuthorizationError, InvalidProviderResponseError,
    ProviderTimeoutError, ToolPermissionDenied, ToolValidationError,
    classify_failure,
)


def test_failure_taxonomy_is_stable_and_retry_aware():
    assert classify_failure(AuthenticationError("x")) == ("authentication", False)
    assert classify_failure(AuthorizationError("x")) == ("authorization", False)
    assert classify_failure(ProviderTimeoutError("x")) == ("read_timeout", True)
    assert classify_failure(InvalidProviderResponseError("x")) == ("malformed_response", True)
    assert classify_failure(ToolValidationError("x")) == ("tool_validation", False)
    assert classify_failure(ToolPermissionDenied("x")) == ("tool_permission_denied", False)
