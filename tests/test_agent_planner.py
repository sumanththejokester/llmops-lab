from app.agent.base_tool import BaseTool
from app.agent.planner import AgentPlanner
from app.agent.registry import ToolRegistry


class FakeTool(BaseTool):
    name = "fake_tool"
    description = "A fake tool used for testing."

    def run(self, arguments):
        return "fake"


class FakeGateway:
    def __init__(self):
        self.calls = []

    def generate(self, prompt, model=None, provider=None, **kwargs):
        self.calls.append({
            "prompt": prompt,
            "model": model,
            "provider": provider,
            "kwargs": kwargs,
        })

        class Result:
            pass


        result = Result()
        result.text = "planned response"
        result.model = model or "test-model"
        result.provider = provider or "test-provider"
        result.latency_ms = 10.0

        return result


def test_planner_lists_available_tools():
    registry = ToolRegistry()
    registry.register(FakeTool())

    planner = AgentPlanner(
        gateway=FakeGateway(),
        tool_registry=registry,
    )

    prompt = planner.build_prompt("Do something")

    assert "fake_tool" in prompt
    assert "A fake tool used for testing." in prompt


def test_planner_handles_no_tools():
    registry = ToolRegistry()

    planner = AgentPlanner(
        gateway=FakeGateway(),
        tool_registry=registry,
    )

    prompt = planner.build_prompt("Hello")

    assert "No tools available." in prompt


def test_planner_includes_user_input():
    registry = ToolRegistry()

    planner = AgentPlanner(
        gateway=FakeGateway(),
        tool_registry=registry,
    )

    prompt = planner.build_prompt("Calculate 10 + 20")

    assert "Calculate 10 + 20" in prompt


def test_planner_includes_history():
    registry = ToolRegistry()

    planner = AgentPlanner(
        gateway=FakeGateway(),
        tool_registry=registry,
    )

    history = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi"},
    ]

    prompt = planner.build_prompt(
        "What next?",
        history=history,
    )

    assert "user: Hello" in prompt
    assert "assistant: Hi" in prompt


def test_planner_calls_gateway():
    gateway = FakeGateway()
    registry = ToolRegistry()

    planner = AgentPlanner(
        gateway=gateway,
        tool_registry=registry,
        model="test-model",
        provider="test-provider",
    )

    response = planner.plan("Hello")

    assert response.text == "planned response"
    assert len(gateway.calls) == 1
    assert gateway.calls[0]["model"] == "test-model"
    assert gateway.calls[0]["provider"] == "test-provider"


def test_planner_returns_metadata():
    planner = AgentPlanner(
        gateway=FakeGateway(),
        tool_registry=ToolRegistry(),
    )

    response = planner.plan("Hello")

    assert response.metadata["model"] == "test-provider" or response.metadata["model"] == "test-model"
    assert response.metadata["provider"] == "test-provider"
    assert response.metadata["latency_ms"] == 10.0


def test_planner_preserves_generation_kwargs():
    gateway = FakeGateway()

    planner = AgentPlanner(
        gateway=gateway,
        tool_registry=ToolRegistry(),
    )

    planner.plan(
        "Hello",
        temperature=0.0,
        num_predict=128,
    )

    assert gateway.calls[0]["kwargs"]["temperature"] == 0.0
    assert gateway.calls[0]["kwargs"]["num_predict"] == 128
    
def test_plan_accepts_model_and_provider_overrides():
    gateway = FakeGateway()
    planner = AgentPlanner(
        gateway=gateway,
        tool_registry=ToolRegistry(),
        model="default-model",
        provider="default-provider",
    )

    planner.plan(
        "Hello",
        model="conversation-model",
        provider="conversation-provider",
    )

    assert gateway.calls[0]["model"] == "conversation-model"
    assert gateway.calls[0]["provider"] == "conversation-provider"