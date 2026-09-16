import pytest

from app.rag.context.models import ContextItem, ContextResult
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.prompting.models import PromptConfig, PromptResult


def make_context() -> ContextResult:
    return ContextResult(
        items=[
            ContextItem(
                context_id="context-1",
                chunk_id="chunk-1",
                content="Python is a programming language.",
                score=0.95,
                rank=1,
            ),
            ContextItem(
                context_id="context-2",
                chunk_id="chunk-2",
                content="Python is commonly used for AI applications.",
                score=0.85,
                rank=2,
            ),
        ],
        text=(
            "Python is a programming language.\n\n"
            "Python is commonly used for AI applications."
        ),
        total_characters=89,
        estimated_tokens=22,
    )


def test_builder_returns_prompt_result():
    builder = DefaultPromptBuilder()

    result = builder.build(
        query="What is Python?",
        context=make_context(),
    )

    assert isinstance(result, PromptResult)


def test_builder_includes_system_instruction():
    builder = DefaultPromptBuilder()

    result = builder.build(
        query="What is Python?",
        context=make_context(),
    )

    assert "You are a helpful assistant." in result.system_prompt
    assert "You are a helpful assistant." in result.full_prompt


def test_builder_includes_context():
    builder = DefaultPromptBuilder()

    result = builder.build(
        query="What is Python?",
        context=make_context(),
    )

    assert "Python is a programming language." in result.full_prompt
    assert "Python is commonly used for AI applications." in result.full_prompt


def test_builder_includes_question():
    builder = DefaultPromptBuilder()

    result = builder.build(
        query="What is Python?",
        context=make_context(),
    )

    assert "What is Python?" in result.user_prompt


def test_builder_includes_source_information():
    builder = DefaultPromptBuilder()

    result = builder.build(
        query="What is Python?",
        context=make_context(),
    )

    assert "chunk_id=chunk-1" in result.full_prompt
    assert "chunk_id=chunk-2" in result.full_prompt


def test_builder_can_disable_sources():
    builder = DefaultPromptBuilder()

    config = PromptConfig(include_sources=False)

    result = builder.build(
        query="What is Python?",
        context=make_context(),
        config=config,
    )

    assert "chunk_id=chunk-1" not in result.full_prompt
    assert "Python is a programming language." in result.full_prompt


def test_builder_handles_empty_context():
    builder = DefaultPromptBuilder()

    context = ContextResult(
        items=[],
        text="",
        total_characters=0,
    )

    result = builder.build(
        query="What is Python?",
        context=context,
    )

    assert "No relevant context was retrieved." in result.full_prompt


def test_builder_strips_query_whitespace():
    builder = DefaultPromptBuilder()

    result = builder.build(
        query="   What is Python?   ",
        context=make_context(),
    )

    assert "QUESTION:\nWhat is Python?" in result.user_prompt


def test_empty_query():
    builder = DefaultPromptBuilder()

    with pytest.raises(ValueError):
        builder.build(
            query="   ",
            context=make_context(),
        )


def test_invalid_query_type():
    builder = DefaultPromptBuilder()

    with pytest.raises(TypeError):
        builder.build(
            query=123,
            context=make_context(),
        )


def test_invalid_context_type():
    builder = DefaultPromptBuilder()

    with pytest.raises(TypeError):
        builder.build(
            query="What is Python?",
            context="invalid",
        )
        
def test_build_includes_conversation_history():
    builder = DefaultPromptBuilder()

    context = ContextResult(
        items=[],
        text="",
        total_characters=0,
    )

    history = [
        {
            "role": "user",
            "content": "What is the grand total?",
        },
        {
            "role": "assistant",
            "content": "The grand total is ₹2,899.50.",
        },
    ]

    result = builder.build(
        query="Is that including taxes?",
        context=context,
        conversation_history=history,
    )

    assert "CONVERSATION HISTORY:" in result.full_prompt
    assert "What is the grand total?" in result.full_prompt
    assert "The grand total is ₹2,899.50." in result.full_prompt
    assert "Is that including taxes?" in result.full_prompt