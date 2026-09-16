import pytest

from app.rag.citations.models import Citation, CitationResult


def test_valid_citation():
    citation = Citation(
        citation_id="citation-1",
        chunk_id="chunk-1",
        rank=1,
        score=0.95,
        source="company_policy.pdf",
        page=3,
    )

    assert citation.citation_id == "citation-1"
    assert citation.chunk_id == "chunk-1"
    assert citation.rank == 1
    assert citation.score == 0.95
    assert citation.source == "company_policy.pdf"
    assert citation.page == 3


def test_empty_citation_id():
    with pytest.raises(ValueError):
        Citation(
            citation_id="",
            chunk_id="chunk-1",
            rank=1,
            score=0.95,
        )


def test_empty_chunk_id():
    with pytest.raises(ValueError):
        Citation(
            citation_id="citation-1",
            chunk_id="",
            rank=1,
            score=0.95,
        )


def test_invalid_rank():
    with pytest.raises(ValueError):
        Citation(
            citation_id="citation-1",
            chunk_id="chunk-1",
            rank=0,
            score=0.95,
        )


def test_invalid_score():
    with pytest.raises(TypeError):
        Citation(
            citation_id="citation-1",
            chunk_id="chunk-1",
            rank=1,
            score="high",
        )


def test_optional_source():
    citation = Citation(
        citation_id="citation-1",
        chunk_id="chunk-1",
        rank=1,
        score=0.95,
    )

    assert citation.source is None
    assert citation.page is None


def test_citation_result():
    citation = Citation(
        citation_id="citation-1",
        chunk_id="chunk-1",
        rank=1,
        score=0.95,
    )

    result = CitationResult(
        citations=[citation],
    )

    assert result.count == 1
    assert result.citations[0] == citation


def test_empty_citation_result():
    result = CitationResult(citations=[])

    assert result.count == 0