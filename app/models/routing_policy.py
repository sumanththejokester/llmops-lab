from abc import ABC, abstractmethod

from app.models.router import ModelRoute, RoutingRequest


class RoutingPolicy(ABC):
    @abstractmethod
    def select(
        self,
        request: RoutingRequest,
        routes: list[ModelRoute],
    ) -> ModelRoute:
        raise NotImplementedError


class PriorityRoutingPolicy(RoutingPolicy):
    """
    Select the highest-priority enabled route.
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
        ]

        if not candidates:
            raise ValueError("No enabled model routes are available.")

        candidates.sort(
            key=lambda route: route.priority,
            reverse=True,
        )

        return candidates[0]


class PreferredModelRoutingPolicy(RoutingPolicy):
    """
    Prefer the explicitly requested model/provider,
    then fall back to priority routing.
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
        ]

        if not candidates:
            raise ValueError("No enabled model routes are available.")

        if request.preferred_model is not None:
            preferred = [
                route
                for route in candidates
                if route.model == request.preferred_model
            ]

            if request.preferred_provider is not None:
                preferred = [
                    route
                    for route in preferred
                    if route.provider == request.preferred_provider
                ]

            if preferred:
                preferred.sort(
                    key=lambda route: route.priority,
                    reverse=True,
                )
                return preferred[0]

        if request.preferred_provider is not None:
            provider_routes = [
                route
                for route in candidates
                if route.provider == request.preferred_provider
            ]

            if provider_routes:
                provider_routes.sort(
                    key=lambda route: route.priority,
                    reverse=True,
                )
                return provider_routes[0]

        candidates.sort(
            key=lambda route: route.priority,
            reverse=True,
        )

        return candidates[0]