from app.models.router import ModelRoute, RoutingRequest
from app.models.routing_policy import RoutingPolicy


class ConstraintRoutingPolicy(RoutingPolicy):
    """
    Select a model route while respecting quality and latency
    constraints, with optional model/provider preferences.
    """

    def select(
        self,
        request: RoutingRequest,
        routes: list[ModelRoute],
    ) -> ModelRoute:
        candidates = [
            route
            for route in routes
            if route.enabled
            and self._satisfies_constraints(route, request)
        ]

        if not candidates:
            raise ValueError(
                "No model routes satisfy the requested constraints."
            )

        preferred = self._preferred_candidates(
            request,
            candidates,
        )

        if preferred:
            candidates = preferred

        candidates.sort(
            key=lambda route: (
                route.priority,
                self._quality_score(route),
            ),
            reverse=True,
        )

        return candidates[0]

    @staticmethod
    def _quality_score(route: ModelRoute) -> float:
        return float(
            route.metadata.get(
                "quality_score",
                0.0,
            )
        )

    @classmethod
    def _satisfies_constraints(
        cls,
        route: ModelRoute,
        request: RoutingRequest,
    ) -> bool:
        metadata = route.metadata

        if request.min_quality is not None:
            quality = metadata.get("quality_score")

            if quality is None:
                return False

            if float(quality) < request.min_quality:
                return False

        if request.max_latency_ms is not None:
            latency = metadata.get(
                "expected_latency_ms"
            )

            if latency is None:
                return False

            if float(latency) > request.max_latency_ms:
                return False

        return True

    @staticmethod
    def _preferred_candidates(
        request: RoutingRequest,
        routes: list[ModelRoute],
    ) -> list[ModelRoute]:
        candidates = routes

        if request.preferred_model is not None:
            candidates = [
                route
                for route in candidates
                if route.model == request.preferred_model
            ]

            if request.preferred_provider is not None:
                candidates = [
                    route
                    for route in candidates
                    if route.provider == request.preferred_provider
                ]

            if candidates:
                return candidates

        if request.preferred_provider is not None:
            candidates = [
                route
                for route in routes
                if route.provider == request.preferred_provider
            ]

            if candidates:
                return candidates

        return []