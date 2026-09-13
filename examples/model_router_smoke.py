from app.models.gateway import ModelGateway
from app.models.registry import ModelRegistry
from app.models.router import ModelRoute, RoutingRequest
from app.models.router_service import ModelRouter


def main():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="qwen3:4b",
                provider="ollama",
                priority=10,
                metadata={
                    "quality_score": 0.90,
                    "expected_latency_ms": 15000,
                },
            )
        ]
    )

    router = ModelRouter(
        registry=registry,
    )

    gateway = ModelGateway(
        router=router,
    )

    request = RoutingRequest(
        prompt="What is the capital of France? Answer in one sentence.",
        task_type="question_answering",
        min_quality=0.80,
        max_latency_ms=20000,
    )

    result = gateway.generate_routed(
        prompt=request.prompt,
        routing_request=request,
        temperature=0.0,
        num_predict=256,
        think=False,
    )

    print("\n=== ROUTING DECISION ===")
    print(f"Model: {result.routing_decision.model}")
    print(f"Provider: {result.routing_decision.provider}")
    print(f"Reason: {result.routing_decision.reason}")
    print(f"Policy: {result.routing_decision.metadata['policy']}")

    print("\n=== GENERATION ===")
    print(f"Output: {result.generation.text}")
    print(f"Latency: {result.generation.latency_ms:.2f} ms")
    print(
        f"Prompt tokens: "
        f"{result.generation.prompt_tokens}"
    )
    print(
        f"Completion tokens: "
        f"{result.generation.completion_tokens}"
    )
    print(
        f"Tokens/sec: "
        f"{result.generation.tokens_per_second}"
    )

    print("\n=== TRACE ===")
    print(f"Run ID: {result.run_id}")
    print(f"Trace ID: {result.trace_id}")


if __name__ == "__main__":
    main()