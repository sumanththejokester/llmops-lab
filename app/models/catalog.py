"""Authoritative configured generation-model catalog.

This catalog describes configured candidates only. Quality and latency remain
unknown until produced by a compatible benchmark; they are never fabricated
here for hosted models.
"""

from dataclasses import dataclass, field

from app.core.config import settings
from app.models.groq_provider import GROQ_FREE_MODELS
from app.models.registry import ModelRegistry
from app.models.router import ModelRoute
from app.models.discovery import DiscoveredModel, OllamaDiscovery


@dataclass(frozen=True)
class ModelSpec:
    provider: str
    model: str
    display_name: str
    enabled: bool
    execution: str
    credential_required: bool = False
    free_eligibility: str = "unknown"
    eligibility_verified: bool = False
    capabilities: frozenset[str] = field(default_factory=frozenset)
    priority: int = 0
    metadata: dict[str, object] = field(default_factory=dict)

    @property
    def identity(self) -> tuple[str, str]:
        return self.provider, self.model

    @property
    def disabled_reason(self) -> str | None:
        value = self.metadata.get("disabled_reason")
        return str(value) if value is not None else None

    def to_route(self) -> ModelRoute:
        metadata = {
            "display_name": self.display_name,
            "execution": self.execution,
            "credential_required": self.credential_required,
            "free_eligibility": self.free_eligibility,
            "eligibility_verified": self.eligibility_verified,
            "capabilities": sorted(self.capabilities),
            **self.metadata,
        }
        return ModelRoute(
            provider=self.provider,
            model=self.model,
            priority=self.priority,
            enabled=self.enabled,
            metadata=metadata,
        )


class ModelCatalog:
    def __init__(self, specs: list[ModelSpec]):
        self._specs = {(spec.provider, spec.model): spec for spec in specs}

    def list(self, provider: str | None = None, enabled_only: bool = False) -> list[ModelSpec]:
        specs = list(self._specs.values())
        if provider is not None:
            specs = [spec for spec in specs if spec.provider == provider]
        if enabled_only:
            specs = [spec for spec in specs if spec.enabled]
        return specs

    def get(self, provider: str, model: str) -> ModelSpec:
        try:
            return self._specs[(provider, model)]
        except KeyError as exc:
            raise KeyError(f"Model '{provider}/{model}' is not in the catalog.") from exc

    def to_registry(self) -> ModelRegistry:
        return ModelRegistry([spec.to_route() for spec in self._specs.values()])

    def with_performance_profiles(self, profiles) -> "ModelCatalog":
        """Return a catalog with compatible measured metadata overlaid."""
        profile_map = {
            (profile.provider, profile.model): profile
            for profile in profiles
        }
        updated = []
        for spec in self._specs.values():
            profile = profile_map.get((spec.provider, spec.model))
            if profile is None:
                updated.append(spec)
                continue
            metadata = {
                **spec.metadata,
                **profile.to_metadata(),
            }
            updated.append(
                ModelSpec(
                    provider=spec.provider,
                    model=spec.model,
                    display_name=spec.display_name,
                    enabled=spec.enabled,
                    execution=spec.execution,
                    credential_required=spec.credential_required,
                    free_eligibility=spec.free_eligibility,
                    eligibility_verified=spec.eligibility_verified,
                    capabilities=spec.capabilities,
                    priority=spec.priority,
                    metadata=metadata,
                )
            )
        return ModelCatalog(updated)


def _merge_discovery(catalog: ModelCatalog, discovered: list[DiscoveredModel]) -> ModelCatalog:
    updated: dict[tuple[str, str], ModelSpec] = {spec.identity: spec for spec in catalog.list()}
    for item in discovered:
        current = updated.get((item.provider, item.model))
        metadata = {**(current.metadata if current else {}), **item.metadata()}
        if current is None:
            updated[item.provider, item.model] = ModelSpec(
                provider=item.provider, model=item.model, display_name=f"{item.model} (discovered)",
                enabled=False, execution="local", capabilities=frozenset(), priority=-100,
                metadata={**metadata, "disabled_reason": "discovered_not_configured"},
            )
        else:
            updated[item.provider, item.model] = ModelSpec(
                provider=current.provider, model=current.model, display_name=current.display_name,
                enabled=current.enabled, execution=current.execution,
                credential_required=current.credential_required, free_eligibility=current.free_eligibility,
                eligibility_verified=current.eligibility_verified, capabilities=current.capabilities,
                priority=current.priority, metadata=metadata,
            )
    return ModelCatalog(list(updated.values()))


def build_model_catalog(*, discovery: OllamaDiscovery | None = None,
                        refresh_discovery: bool = False) -> ModelCatalog:
    local_metadata = {
        "quality_score": 0.90,
        "expected_latency_ms": 15000,
        "profile_source": "illustrative_demo_metadata",
    }
    specs = [
        ModelSpec(
            provider="ollama",
            model="qwen3:4b",
            display_name="Qwen 3 4B (local)",
            enabled=True,
            execution="local",
            capabilities=frozenset({"chat", "tools", "reasoning"}),
            priority=10,
            metadata=local_metadata,
        ),
        ModelSpec(
            provider="ollama",
            model="qwen3:8b",
            display_name="Qwen 3 8B (local)",
            enabled=True,
            execution="local",
            capabilities=frozenset({"chat", "tools", "reasoning"}),
            priority=9,
            metadata={
                "quality_score": 0.92,
                "expected_latency_ms": 30000,
                "profile_source": "illustrative_demo_metadata",
            },
        ),
    ]
    specs.extend(
        ModelSpec(
            provider="groq",
            model=model,
            display_name=f"{model} (Groq)",
            enabled=bool(
                settings.groq_api_key
                and settings.groq_free_eligibility_verified
            ),
            execution="hosted",
            credential_required=True,
            free_eligibility="provider_documentation",
            eligibility_verified=False,
            capabilities=frozenset({"chat"}),
            priority=6,
            metadata={"disabled_reason": (
                None if settings.groq_api_key and settings.groq_free_eligibility_verified
                else ("missing_api_key" if not settings.groq_api_key else "free_eligibility_not_verified")
            )},
        )
        for model in sorted(GROQ_FREE_MODELS)
    )
    specs.append(
        ModelSpec(
            provider="openrouter",
            model="openrouter/free",
            display_name="OpenRouter Free Models Router",
            enabled=bool(
                settings.openrouter_api_key
                and settings.openrouter_free_eligibility_verified
            ),
            execution="hosted",
            credential_required=True,
            free_eligibility="provider_documentation",
            eligibility_verified=False,
            capabilities=frozenset({"chat"}),
            priority=5,
            metadata={"disabled_reason": (
                None if settings.openrouter_api_key and settings.openrouter_free_eligibility_verified
                else ("missing_api_key" if not settings.openrouter_api_key else "free_eligibility_not_verified")
            )},
        )
    )
    specs.append(
        ModelSpec(
            provider="ollama",
            model="llama3.2:3b",
            display_name="Llama 3.2 3B (local)",
            enabled=True,
            execution="local",
            capabilities=frozenset({"chat", "tools"}),
            priority=8,
            metadata={
                "quality_score": 0.80,
                "expected_latency_ms": 18000,
                "profile_source": "illustrative_demo_metadata",
            },
        )
    )
    catalog = ModelCatalog(specs)
    if discovery is not None:
        result = discovery.discover(refresh=refresh_discovery)
        if result.available:
            catalog = _merge_discovery(catalog, list(result.models))
    return catalog
