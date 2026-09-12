import ollama


response = ollama.chat(
    model="qwen3:4b",
    messages=[
        {
            "role": "user",
            "content": "Explain LLMOps in one sentence.",
        }
    ],
)

print(response.message.content)