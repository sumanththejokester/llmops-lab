import pytest

from app.rag.context.models import ContextItem, ContextResult


def test_context_item():
    item = ContextItem(
        context_id="context-1",
        chunk_id="chunk-1",
        content="Python is used for AI.",
        score=0.95,
        rank=1,
    )

    assert item.context_id == "context-1"
    assert item.chunk_id == "chunk-1"
    assert item.content == "Python is used for AI."
    assert item.score == 0.95
    assert item.rank == 1


def test_context_item_rejects_empty_context_id():
    with pytest.raises(ValueError):
        ContextItem(
            context_id="",
            chunk_id="chunk-1",
            content="test",
            score=0.9,
            rank=1,
        )


def test_context_item_rejects_empty_chunk_id():
    with pytest.raises(ValueError):
        ContextItem(
            context_id="context-1",
            chunk_id="",
            content="test",
            score=0.9,
            rank=1,
        )


def test_context_item_rejects_empty_content():
    with pytest.raises(ValueError):
        ContextItem(
            context_id="context-1",
            chunk_id="chunk-1",
            content="   ",
            score=0.9,
            rank=1,
        )


def test_context_item_rejects_invalid_score():
    with pytest.raises(TypeError):
        ContextItem(
            context_id="context-1",
            chunk_id="chunk-1",
            content="test",
            score="high",
            rank=1,
        )


def test_context_item_rejects_invalid_rank():
    with pytest.raises(ValueError):
        ContextItem(
            context_id="context-1",
            chunk_id="chunk-1",
            content="test",
            score=0.9,
            rank=0,
        )


def test_context_result():
    item = ContextItem(
        context_id="context-1",
        chunk_id="chunk-1",
        content="Python is used for AI.",
        score=0.95,
        rank=1,
    )

    result = ContextResult(
        items=[item],
        text="[Source 1]\nPython is used for AI.",
        total_characters=len("[Source 1]\nPython is used for AI."),
    )

    assert result.count == 1
    assert result.items[0] is item
    assert result.total_characters == len(result.text)


def test_empty_context_result():
    result = ContextResult(
        items=[],
        text="",
        total_characters=0,
    )

    assert result.count == 0
    assert result.text == ""