from app.models.router import ModelRoute


class ModelRegistry:
    def __init__(
        self,
        routes: list[ModelRoute] | None = None,
    ):
        self._routes: dict[tuple[str, str], ModelRoute] = {}

        if routes is not None:
            for route in routes:
                self.register(route)

    def register(self, route: ModelRoute) -> None:
        key = (route.provider, route.model)

        if key in self._routes:
            raise ValueError(
                f"Model route '{route.provider}/{route.model}' "
                "is already registered."
            )

        self._routes[key] = route

    def register_many(self, routes: list[ModelRoute]) -> None:
        for route in routes:
            self.register(route)

    def get(
        self,
        model: str,
        provider: str = "ollama",
    ) -> ModelRoute:
        key = (provider, model)

        try:
            return self._routes[key]
        except KeyError as exc:
            raise KeyError(
                f"Model route '{provider}/{model}' was not found."
            ) from exc

    def list(
        self,
        provider: str | None = None,
        enabled_only: bool = False,
    ) -> list[ModelRoute]:
        routes = list(self._routes.values())

        if provider is not None:
            routes = [
                route
                for route in routes
                if route.provider == provider
            ]

        if enabled_only:
            routes = [
                route
                for route in routes
                if route.enabled
            ]

        return routes

    def remove(
        self,
        model: str,
        provider: str = "ollama",
    ) -> None:
        key = (provider, model)

        if key not in self._routes:
            raise KeyError(
                f"Model route '{provider}/{model}' was not found."
            )

        del self._routes[key]

    def __len__(self) -> int:
        return len(self._routes)