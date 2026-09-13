from app.models.constraint_policy import ConstraintRoutingPolicy
from app.models.registry import ModelRegistry
from app.models.router import (
    RoutingDecision,
    RoutingRequest,
)
from app.models.routing_policy import (
    PreferredModelRoutingPolicy,
    RoutingPolicy,
)


class ModelRouter:
    def __init__(
        self,
        registry: ModelRegistry,
        policy: RoutingPolicy | None = None,
    ):
        self.registry = registry

        self.default_policy = (
            policy
            if policy is not None
            else PreferredModelRoutingPolicy()
        )

        self.constraint_policy = ConstraintRoutingPolicy()

    def route(
        self,
        request: RoutingRequest,
    ) -> RoutingDecision:
        routes = self.registry.list(
            enabled_only=True,
        )

        if not routes:
            raise ValueError(
                "No enabled model routes are available."
            )

        policy = self._select_policy(request)

        selected = policy.select(
            request,
            routes,
        )

        reason = self._build_reason(
            request=request,
            model=selected.model,
            provider=selected.provider,
        )

        return RoutingDecision(
            model=selected.model,
            provider=selected.provider,
            reason=reason,
            metadata={
                "task_type": request.task_type,
                "priority": selected.priority,
                "route_metadata": selected.metadata,
                "policy": policy.__class__.__name__,
            },
        )

    def _select_policy(
        self,
        request: RoutingRequest,
    ) -> RoutingPolicy:
        if (
            request.min_quality is not None
            or request.max_latency_ms is not None
        ):
            return self.constraint_policy

        return self.default_policy

    @staticmethod
    def _build_reason(
        request: RoutingRequest,
        model: str,
        provider: str,
    ) -> str:
        if (
            request.preferred_model is not None
            and request.preferred_model == model
        ):
            return (
                f"Selected preferred model "
                f"'{provider}/{model}'."
            )

        if request.preferred_provider is not None:
            if request.preferred_provider == provider:
                return (
                    f"Selected model '{provider}/{model}' "
                    f"from preferred provider."
                )

        if (
            request.min_quality is not None
            or request.max_latency_ms is not None
        ):
            return (
                f"Selected model '{provider}/{model}' "
                f"that satisfies the requested constraints."
            )

        return (
            f"Selected highest-priority available route "
            f"'{provider}/{model}'."
        )