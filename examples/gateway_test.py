from app.models.gateway import ModelGateway


gateway = ModelGateway()

result = gateway.generate(
    prompt="Explain LLMOps in exactly three bullet points.",
)

print("\n--- RESPONSE ---")
print(result.text)

print("\n--- METADATA ---")
print(f"Model: {result.model}")
print(f"Provider: {result.provider}")
print(f"Latency: {result.latency_ms:.2f} ms")
print(f"Prompt tokens: {result.prompt_tokens}")
print(f"Completion tokens: {result.completion_tokens}")
print(f"Tokens/sec: {result.tokens_per_second:.2f}")