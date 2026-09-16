import pytest

from app.rag.citations.builder import CitationBuilder
from app.rag.context.models import ContextItem, ContextResult


def make_context() -> ContextResult:
    return ContextResult(
        items=[
            ContextItem(
                context_id="context-1",
                chunk_id="chunk-1",
                content="First source content.",
                score=0.95,
                rank=1,
                metadata={
                    "source": "company_policy.pdf",
                    "page": 3,
                },
            ),
            ContextItem(
                context_id="context-2",
                chunk_id="chunk-2",
                content="Second source content.",
                score=0.85,
                rank=2,
                metadata={
                    "source": "company_policy.pdf",
                    "page": 4,
                },
            ),
        ],
        text=(
            "First source content.\n\n"
            "Second source content."
        ),
        total_characters=43,
        estimated_tokens=11,
    )


def test_builder_returns_citation_result():
    builder = CitationBuilder()

    result = builder.build(make_context())

    assert result.count == 2


def test_citation_ids_are_deterministic():
    builder = CitationBuilder()

    result = builder.build(make_context())

    assert result.citations[0].citation_id == "citation-1"
    assert result.citations[1].citation_id == "citation-2"


def test_chunk_ids_are_preserved():
    builder = CitationBuilder()

    result = builder.build(make_context())

    assert result.citations[0].chunk_id == "chunk-1"
    assert result.citations[1].chunk_id == "chunk-2"


def test_ranks_and_scores_are_preserved():
    builder = CitationBuilder()

    result = builder.build(make_context())

    assert result.citations[0].rank == 1
    assert result.citations[0].score == 0.95

    assert result.citations[1].rank == 2
    assert result.citations[1].score == 0.85


def test_source_and_page_are_extracted():
    builder = CitationBuilder()

    result = builder.build(make_context())

    assert result.citations[0].source == "company_policy.pdf"
    assert result.citations[0].page == 3

    assert result.citations[1].source == "company_policy.pdf"
    assert result.citations[1].page == 4


def test_metadata_is_preserved():
    builder = CitationBuilder()

    result = builder.build(make_context())

    assert result.citations[0].metadata["source"] == "company_policy.pdf"
    assert result.citations[0].metadata["page"] == 3


def test_empty_context():
    context = ContextResult(
        items=[],
        text="",
        total_characters=0,
    )

    builder = CitationBuilder()

    result = builder.build(context)

    assert result.count == 0
    assert result.citations == []


def test_invalid_context():
    builder = CitationBuilder()

    with pytest.raises(TypeError):
        builder.build("invalid")