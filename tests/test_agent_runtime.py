from app.agent.config import AgentConfig
from app.agent.executor import AgentExecutor
from app.agent.parser import AgentResponseParser
from app.agent.planner import AgentPlanner
from app.agent.registry import ToolRegistry
from app.agent.runtime import AgentRuntime
from app.agent.safety import AgentSafety


class FakeGateway:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def generate(self, prompt, model=None, provider=None, **kwargs):
        self.calls.append(
            {
                "prompt": prompt,
                "model": model,
                "provider": provider,
            }
        )

        class Result:
            pass

        result = Result()
        result.text = next(self.responses)
        result.model = model or "test-model"
        result.provider = provider or "test-provider"
        result.latency_ms = 1.0

        return result


def build_runtime(responses, tools=None, config=None):
    registry = ToolRegistry()

    if tools:
        registry.register_many(tools)

    gateway = FakeGateway(responses)

    planner = AgentPlanner(
        gateway=gateway,
        tool_registry=registry,
    )

    parser = AgentResponseParser()

    executor = AgentExecutor(
        registry,
        safety=AgentSafety(),
    )

    runtime = AgentRuntime(
        planner=planner,
        parser=parser,
        executor=executor,
        config=config,
    )

    return runtime, gateway


class EchoTool:
    name = "echo"
    description = "Echoes a value."

    def __call__(self, arguments):
        return arguments["value"]


def test_runtime_returns_final_answer():
    runtime, _ = build_runtime([
        "FINAL The answer is 42."
    ])

    result = runtime.run("What is the answer?")

    assert result.success is True
    assert result.output == "The answer is 42."
    assert result.step_count == 1
    assert result.model == "test-model"
    assert result.provider == "test-provider"


def test_runtime_executes_tool_then_returns_answer():
    runtime, gateway = build_runtime(
        [
            'TOOL_CALL {"tool_name": "echo", '
            '"arguments": {"value": "hello"}}',
            "FINAL The tool returned hello.",
        ],
        tools=[EchoTool()],
    )

    result = runtime.run("Use the echo tool.")

    assert result.success is True
    assert result.output == "The tool returned hello."
    assert result.step_count == 2
    assert result.tool_call_count == 1
    assert len(gateway.calls) == 2


def test_runtime_records_tool_output():
    runtime, _ = build_runtime(
        [
            'TOOL_CALL {"tool_name": "echo", '
            '"arguments": {"value": "hello"}}',
            "FINAL Done.",
        ],
        tools=[EchoTool()],
    )

    result = runtime.run("Use echo.")

    assert result.steps[0].tool_output == "hello"
    assert result.steps[0].tool_call.tool_name == "echo"


def test_runtime_handles_tool_error():
    runtime, _ = build_runtime(
        [
            'TOOL_CALL {"tool_name": "missing", '
            '"arguments": {}}',
        ]
    )

    result = runtime.run("Use missing.")

    assert result.success is False
    assert result.error is not None
    assert result.steps[0].error is not None


def test_runtime_respects_max_steps():
    runtime, _ = build_runtime(
        [
            'TOOL_CALL {"tool_name": "echo", '
            '"arguments": {"value": "hello"}}',
            'TOOL_CALL {"tool_name": "echo", '
            '"arguments": {"value": "hello again"}}',
        ],
        tools=[EchoTool()],
        config=AgentConfig(max_steps=2),
    )

    result = runtime.run("Keep going.")

    assert result.success is False
    assert result.step_count == 2
    assert "Maximum agent steps" in result.error


def test_runtime_respects_max_tool_calls():
    runtime, _ = build_runtime(
        [
            'TOOL_CALL {"tool_name": "echo", '
            '"arguments": {"value": "one"}}',
            'TOOL_CALL {"tool_name": "echo", '
            '"arguments": {"value": "two"}}',
            "FINAL Done.",
        ],
        tools=[EchoTool()],
        config=AgentConfig(
            max_steps=10,
            max_tool_calls=1,
        ),
    )

    result = runtime.run("Use tools.")

    assert result.success is False
    assert result.tool_call_count == 1
    assert "tool call limit" in result.error.lower()


def test_runtime_can_finish_after_last_allowed_tool_call():
    runtime, _ = build_runtime(
        [
            'TOOL_CALL {"tool_name": "echo", "arguments": {"value": "one"}}',
            "FINAL Done after the tool.",
        ],
        tools=[EchoTool()],
        config=AgentConfig(max_tool_calls=1),
    )

    result = runtime.run("Use one tool then answer.")

    assert result.success is True
    assert result.tool_call_count == 1
    assert result.output == "Done after the tool."


def test_runtime_disables_tool_execution():
    runtime, _ = build_runtime(
        ['TOOL_CALL {"tool_name": "echo", "arguments": {"value": "one"}}'],
        tools=[EchoTool()],
        config=AgentConfig(tools_enabled=False),
    )

    result = runtime.run("Do not use tools.")

    assert result.success is False
    assert "disabled" in result.steps[0].error.lower()


def test_runtime_rejects_empty_input():
    runtime, _ = build_runtime([
        "FINAL Done."
    ])

    try:
        runtime.run("")
        assert False
    except ValueError as exc:
        assert "user_input" in str(exc)


def test_runtime_rejects_non_string_input():
    runtime, _ = build_runtime([
        "FINAL Done."
    ])

    try:
        runtime.run(123)
        assert False
    except TypeError as exc:
        assert "user_input" in str(exc)


def test_runtime_preserves_generation_kwargs():
    runtime, gateway = build_runtime([
        "FINAL Done."
    ])

    runtime.run(
        "Hello",
        temperature=0.0,
        num_predict=128,
    )

    assert len(gateway.calls) == 1
    
def test_runtime_forwards_model_and_provider_overrides():
    runtime, gateway = build_runtime(
        ["FINAL Hello"]
    )

    result = runtime.run(
        "Hello",
        model="conversation-model",
        provider="conversation-provider",
    )

    assert result.success is True
    assert gateway.calls[0]["model"] == "conversation-model"
    assert gateway.calls[0]["provider"] == "conversation-provider"


def test_runtime_checkpoint_restore_does_not_repeat_completed_tool():
    runtime, gateway = build_runtime([
        'TOOL_CALL {"tool_name": "echo", "arguments": {"value": "once"}}',
        "FINAL Recovered.",
    ], tools=[EchoTool()])
    snapshots = []
    first = runtime.run("Recover me", on_step=lambda state: snapshots.append(AgentRuntime.snapshot(state)))
    assert first.success is True
    assert len(snapshots) == 2

    resumed_runtime, resumed_gateway = build_runtime(["FINAL Recovered."] , tools=[EchoTool()])
    resumed = resumed_runtime.run("Recover me", initial_state=snapshots[0], agent_run_id=first.run_id, agent_trace_id=first.trace_id)
    assert resumed.success is True
    assert resumed.output == "Recovered."
    assert resumed.tool_call_count == 1
    assert len(resumed_gateway.calls) == 1
    assert first.run_id == resumed.run_id


def test_runtime_cancellation_is_not_a_successful_answer():
    runtime, _ = build_runtime(["FINAL Should not run."])
    result = runtime.run("Cancel me", cancelled=lambda: True)
    assert result.success is False
    assert result.output is None
    assert result.metadata["cancelled"] is True
